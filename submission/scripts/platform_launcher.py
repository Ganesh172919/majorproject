"""Production orchestration for START_PLATFORM.ps1. No installation or cloud calls.

Children inherit one console in separate process groups: CTRL_BREAK asks Node
and uvicorn to drain on Windows. A kill-on-close Job Object contains descendants
if a child fails to stop. Only processes created by this invocation are managed.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import secrets
import shutil
import signal
import ssl
import socket
import sqlite3
import subprocess
import sys
import time
from urllib.request import urlopen
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]


class WindowsJob:
    def __init__(self):
        self.handle = None
        self.allocated_console = False
        if os.name != 'nt':
            return
        # uvicorn may re-raise SIGBREAK during teardown. Keep it inside this
        # private console; the wrapper requests shutdown through stop.request.
        signal.signal(signal.SIGBREAK, lambda *_: None)
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        class Basic(ctypes.Structure):
            _fields_ = [('process_time', ctypes.c_int64), ('job_time', ctypes.c_int64),
                        ('flags', wintypes.DWORD), ('min_ws', ctypes.c_size_t), ('max_ws', ctypes.c_size_t),
                        ('active', wintypes.DWORD), ('affinity', ctypes.c_size_t),
                        ('priority', wintypes.DWORD), ('scheduling', wintypes.DWORD)]
        class Counters(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ('read_ops', 'write_ops', 'other_ops', 'read_bytes', 'write_bytes', 'other_bytes')]
        class Extended(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', Counters), ('process_limit', ctypes.c_size_t),
                        ('job_limit', ctypes.c_size_t), ('process_peak', ctypes.c_size_t), ('job_peak', ctypes.c_size_t)]
        info = Extended()
        info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        self.handle = self.kernel.CreateJobObjectW(None, None)
        if not self.handle or not self.kernel.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        processes = (wintypes.DWORD * 1)()
        if not self.kernel.GetConsoleProcessList(processes, 1):
            if not self.kernel.AllocConsole():
                raise ctypes.WinError(ctypes.get_last_error())
            self.allocated_console = True
            self.kernel.GetConsoleWindow.restype = wintypes.HWND
            ctypes.windll.user32.ShowWindow(self.kernel.GetConsoleWindow(), 0)

    def add(self, process):
        if self.handle and not self.kernel.AssignProcessToJobObject(self.handle, wintypes.HANDLE(process._handle)):
            process.terminate()
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None
        if self.allocated_console:
            self.kernel.FreeConsole()


def arguments():
    p = argparse.ArgumentParser(description=__doc__)
    for name, default in [('gateway', 3000), ('ml', 8000), ('portal', 8001), ('agentic', 8020)]:
        p.add_argument(f'--{name}-port', type=int, default=default)
    p.add_argument('--ml-workers', type=int, default=2)
    p.add_argument('--portal-workers', type=int, default=4)
    p.add_argument('--lan', action='store_true')
    p.add_argument('--demo', action='store_true')
    p.add_argument('--skip-build', action='store_true')
    p.add_argument('--native-workers', action='store_true', help='Opt into native uvicorn workers on Windows instead of adjacent-port instances')
    p.add_argument('--database', type=Path)
    p.add_argument('--smoke-seconds', type=int, default=0, help='Stop after readiness plus N seconds, for verification')
    p.add_argument('--control-dir', type=Path)
    p.add_argument('--settings', type=Path)
    args = p.parse_args()
    if args.settings:
        settings = json.loads(args.settings.read_text(encoding='utf-8-sig'))
        supplied = p.parse_args(settings['arguments'])
        supplied.control_dir = args.control_dir
        args = supplied
    if not all(1 <= n <= 8 for n in [args.ml_workers, args.portal_workers]):
        p.error('Worker counts must be between 1 and 8')
    args.split_instances = os.name == 'nt' and not args.native_workers
    ports = [args.gateway_port, args.agentic_port]
    ports += [args.ml_port + 2*i for i in range(args.ml_workers if args.split_instances else 1)]
    ports += [args.portal_port + 2*i for i in range(args.portal_workers if args.split_instances else 1)]
    if len(set(ports)) != len(ports) or any(not 1 <= n <= 65535 for n in ports):
        p.error('All base and adjacent instance ports must be distinct and between 1 and 65535')
    args.ports = ports
    return args


def drain_children(children, job, stop_files, use_stop_files, grace_seconds=60):
    """Drain ingress before its dependencies within one shared time budget.

    Serial interpreter teardown also avoids simultaneous native-model cleanup
    on memory-constrained Windows hosts. A zero exit after Job containment is
    still recorded as forced when it missed the graceful-drain deadline.
    """
    deadline = time.monotonic() + grace_seconds
    rows = {}
    try:
        for name, process in reversed(children):
            started = time.monotonic()
            signal_error = None
            if process.poll() is None:
                try:
                    if use_stop_files:
                        stop_files[name].write_text('stop\n')
                    else:
                        process.send_signal(signal.CTRL_BREAK_EVENT if os.name == 'nt' else signal.SIGTERM)
                except OSError as exc:
                    signal_error = type(exc).__name__
                    try:
                        process.send_signal(signal.CTRL_BREAK_EVENT if os.name == 'nt' else signal.SIGTERM)
                    except OSError:
                        pass
                try:
                    process.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    pass
            code = process.poll()
            rows[name] = {'service': name, 'graceful': code == 0, 'exited_before_deadline': code is not None,
                          'exit_code': code, 'drain_seconds': round(time.monotonic() - started, 3)}
            if signal_error:
                rows[name]['stop_request_error'] = signal_error
    finally:
        # This Job owns only this launcher's descendants. It contains any
        # timed-out workers; unrelated local services are never enumerated.
        job.close()
        for name, process in children:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
            rows.setdefault(name, {'service': name, 'graceful': False, 'exited_before_deadline': False,
                                   'exit_code': None})['final_exit_code'] = process.returncode
    return [rows[name] for name, _ in children]


def build_if_needed(skip):
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    if not npm:
        raise RuntimeError('npm is required; install the documented project prerequisites first')
    for folder, entry in [('frontend', 'dist/index.html'), ('backend/node-api', 'dist/server.js')]:
        base = ROOT / folder
        output = base / entry
        sources = [p for p in (base / 'src').rglob('*') if p.is_file()]
        sources += [p for p in base.iterdir() if p.is_file() and p.suffix in ('.json', '.ts', '.html')]
        if folder == 'frontend':
            sources += [ROOT / 'Approch-1/webapp/static/project-mark.svg']
            sources += [p for p in (base/'public').rglob('*') if p.is_file()]
        outdated = not output.exists() or any(p.stat().st_mtime > output.stat().st_mtime for p in sources)
        if skip:
            if not output.exists():
                raise RuntimeError(f'{entry} missing in {folder}; run without -SkipBuild')
            if outdated:
                print(f'Warning: -SkipBuild uses older output in {folder}', flush=True)
        elif outdated:
            subprocess.run([npm, 'run', 'build'], cwd=base, check=True)


def backup_database(path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        return
    target = ROOT / '.build/db-backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target.mkdir(parents=True)
    # SQLite's backup API captures committed WAL content consistently.
    with sqlite3.connect(path) as source, sqlite3.connect(target / path.name) as copy:
        source.backup(copy)
    for suffix in ('-wal', '-shm'):
        sidecar = Path(str(path) + suffix)
        try:
            shutil.copy2(sidecar, target / sidecar.name)
        except FileNotFoundError:
            pass  # A checkpoint may remove a sidecar between stat and copy.
    print('Database backup saved under .build/db-backups/', flush=True)


def ready(url, tls_context=None):
    try:
        with urlopen(url, timeout=2, context=tls_context if url.startswith("https:") else None) as response:
            data = json.load(response)
        valid = data.get('status') in ('ready', 'healthy') or (data.get('status') == 'online' and data.get('database_connected') is True)
        return data if valid else None
    except Exception:
        return None


def environment(args):
    env = os.environ.copy()
    env.update({key: '1' for key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'TORCH_NUM_THREADS')})
    env.update(NODE_ENV='production', WEBAPP_DEBUG='false', AUTH_FALLBACK_MODE='off',
               WEBAPP_HOST='127.0.0.1', WEBAPP_PORT=str(args.portal_port), WEBAPP_WORKERS=str(args.portal_workers),
               ML_WORKERS=str(args.ml_workers), ENABLE_DEMO_LOGIN=str(args.demo).lower(),
               GATEWAY_HOST='0.0.0.0' if args.lan else '127.0.0.1', PORT=str(args.gateway_port),
               ML_SERVICE_URL=f'http://127.0.0.1:{args.ml_port}', UNIFIED_WEBAPP_URL=f'http://127.0.0.1:{args.portal_port}',
               AGENTIC_SERVICE_URL=f'http://127.0.0.1:{args.agentic_port}')
    # Explicit single origins must take precedence over any inherited pool.
    env['ML_SERVICE_URLS'] = ','.join(f'http://127.0.0.1:{args.ml_port+2*i}' for i in range(args.ml_workers if args.split_instances else 1))
    env['UNIFIED_WEBAPP_URLS'] = ','.join(f'http://127.0.0.1:{args.portal_port+2*i}' for i in range(args.portal_workers if args.split_instances else 1))
    env['AGENTIC_SERVICE_URLS'] = env['AGENTIC_SERVICE_URL']
    if args.portal_port != 8001 and 'PUBLIC_PORTAL_URL' not in env:
        env['PUBLIC_PORTAL_URL'] = env['UNIFIED_WEBAPP_URL']
    if len(env.get('SESSION_SECRET', '')) < 32 or env.get('SESSION_SECRET') in ('change-me', 'your-secret-here'):
        env['SESSION_SECRET'] = secrets.token_hex(32)
    db = args.database or Path(env.get('DATABASE_PATH', str(ROOT / 'Approch-1/database/claims_decision.db')))
    if not db.is_absolute():
        db = ROOT / 'Approch-1' / db
    db = db.resolve()
    env['DATABASE_PATH'] = str(db)
    return env, db


def main():
    args = arguments()
    stop_file = args.control_dir / 'stop.request' if args.control_dir else None
    for port in args.ports:
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1', port)) == 0:
                raise RuntimeError(f'Port {port} is occupied. Stop its service yourself or choose another port; no existing process was stopped.')
    build_if_needed(args.skip_build)
    env, database = environment(args)
    backup_database(database)
    logs = ROOT / '.build/platform-logs' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    logs.mkdir(parents=True)
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node.js is required')
    # Reuse the gateway's existing dotenv loader, returning only a non-secret
    # scalar. No environment files are copied and no credentials are printed.
    reader = 'import ' + json.dumps((ROOT/'backend/node-api/dist/env.js').as_uri()) + '; process.stdout.write(JSON.stringify({rate:Number(process.env.INR_PER_MODEL_UNIT ?? 83),cert:process.env.TLS_CERT_PATH||"",key:process.env.TLS_KEY_PATH||""}))'
    resolved = subprocess.run([node, '--input-type=module', '-e', reader], cwd=ROOT, env=env, capture_output=True, text=True, timeout=10, check=True)
    try:
        public_settings = json.loads(resolved.stdout)
        rate = float(public_settings["rate"])
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError
    except (TypeError, ValueError):
        raise RuntimeError('INR_PER_MODEL_UNIT must be finite and positive') from None
    env['INR_PER_MODEL_UNIT'] = str(rate)
    cert_path, key_path = public_settings['cert'].strip(), public_settings['key'].strip()
    if bool(cert_path) != bool(key_path):
        raise RuntimeError('TLS_CERT_PATH and TLS_KEY_PATH must both be configured')
    protocol = 'https' if cert_path else 'http'
    tls_context = ssl.create_default_context(cafile=cert_path) if cert_path else None
    env['TLS_CERT_PATH'], env['TLS_KEY_PATH'] = cert_path, key_path
    commands = []
    expected_workers = {}
    for index, origin in enumerate(env['ML_SERVICE_URLS'].split(',')):
        workers = 1 if args.split_instances else args.ml_workers
        port = urlsplit(origin).port
        url = origin + '/health/ready'
        expected_workers[url] = workers
        commands.append((f'ml-{index+1}', [sys.executable, '-u', 'submission/scripts/run_platform_uvicorn.py', 'app.main:app', '--app-dir', 'ml-service', '--host', '127.0.0.1', '--port', str(port), '--workers', str(workers), '--timeout-worker-healthcheck', '60'], env, url))
    for index, origin in enumerate(env['UNIFIED_WEBAPP_URLS'].split(',')):
        workers = 1 if args.split_instances else args.portal_workers
        url = origin + '/api/health'
        expected_workers[url] = workers
        portal_env = {**env, 'WEBAPP_WORKERS': str(workers), 'WEBAPP_PORT': str(urlsplit(origin).port)}
        commands.append((f'portal-{index+1}', [sys.executable, '-u', 'Approch-1/scripts/run_webapp.py'], portal_env, url))
    commands += [
        ('agentic', [sys.executable, '-u', 'submission/scripts/run_platform_uvicorn.py', 'app.main:app', '--app-dir', 'Approach-3-Agentic-AI', '--host', '127.0.0.1', '--port', str(args.agentic_port)], env, f'http://127.0.0.1:{args.agentic_port}/health'),
        ('gateway', [node, str(ROOT / 'backend/node-api/dist/server.js')], env, f'{protocol}://127.0.0.1:{args.gateway_port}/api/health/ready'),
    ]
    job, children, files = WindowsJob(), [], []
    service_stops = {name: logs / f'stop-{name}.request' for name, *_ in commands}
    outcome = {'ready': False, 'shutdown': [], 'worker_counts': {'ml': args.ml_workers, 'portal': args.portal_workers, 'agentic': 1, 'gateway': 1}}
    outcome['process_mode'] = 'independent_adjacent_ports' if args.split_instances else 'native_uvicorn_workers'
    try:
        for name, command, child_env, health_url in commands:
            stream = (logs / f'{name}.log').open('wb')
            files.append(stream)
            process = subprocess.Popen(command, cwd=ROOT, env={**child_env, 'PLATFORM_SHUTDOWN_FILE': str(service_stops[name])}, stdout=stream, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0,
                                       start_new_session=os.name != 'nt')
            job.add(process)
            children.append((name, process))
        (logs / 'processes.json').write_text(json.dumps([{'service': n, 'pid': p.pid} for n, p in children], indent=2) + '\n')
        urls = [row[3] for row in commands]
        service_urls = {'ml': env['ML_SERVICE_URLS'].split(','), 'portal': env['UNIFIED_WEBAPP_URLS'].split(','), 'agentic': [env['AGENTIC_SERVICE_URL']]}
        (logs / 'service-urls.json').write_text(json.dumps(service_urls, indent=2)+'\n')
        deadline = time.monotonic() + 120
        observed_workers = {url: set() for url in expected_workers}
        waiting = set(urls)
        while waiting:
            if stop_file and stop_file.exists():
                raise KeyboardInterrupt
            if any(p.poll() is not None for _, p in children):
                raise RuntimeError(f'A platform process exited during startup. Inspect {logs}')
            for url in tuple(waiting):
                data = ready(url, tls_context)
                if not data:
                    continue
                if url in observed_workers:
                    observed_workers[url].add(data.get('worker_pid'))
                    if len(observed_workers[url] - {None}) < expected_workers[url]:
                        continue
                waiting.remove(url)
            if waiting and time.monotonic() >= deadline:
                raise RuntimeError(f'Readiness timed out. Inspect {logs}')
            if waiting:
                time.sleep(.5)
        outcome['ready'] = True
        outcome['ready_worker_counts'] = {url: len(pids) for url, pids in observed_workers.items()}
        host = '127.0.0.1'
        if args.lan:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                    probe.connect(('192.0.2.1', 80))  # Chooses the local interface; sends no packet.
                    host = probe.getsockname()[0]
            except OSError:
                host = socket.gethostbyname(socket.gethostname())
            print(f'Private-LAN firewall command (run manually in an admin shell):\nNew-NetFirewallRule -DisplayName "Fraud Platform {args.gateway_port}" -Direction Inbound -LocalPort {args.gateway_port} -Protocol TCP -Action Allow -Profile Private', flush=True)
        print(f'Platform ready: {protocol}://{host}:{args.gateway_port}\nLogs: {logs}\nPress Ctrl+C to stop all platform children.', flush=True)
        if args.control_dir:
            temporary = args.control_dir / 'ready.tmp'
            temporary.write_text(json.dumps({'url': f'{protocol}://{host}:{args.gateway_port}', 'logs': str(logs), 'service_urls': service_urls}))
            os.replace(temporary, args.control_dir / 'ready.json')
        started = time.monotonic()
        while not args.smoke_seconds or time.monotonic() - started < args.smoke_seconds:
            if stop_file and stop_file.exists():
                break
            if any(p.poll() is not None for _, p in children):
                raise RuntimeError('A platform process exited. See platform logs.')
            time.sleep(.5)
    except KeyboardInterrupt:
        print('Stopping platform services...', flush=True)
    finally:
        outcome['shutdown_grace_seconds'] = 60
        outcome['shutdown_order'] = [name for name, _ in reversed(children)]
        outcome['shutdown_budget_scope'] = 'one shared deadline; ingress before dependencies'
        outcome['shutdown'] = drain_children(children, job, service_stops,
            use_stop_files=os.name == 'nt' and args.split_instances,
            grace_seconds=outcome['shutdown_grace_seconds'])
        for stream in files:
            stream.close()
        (logs / 'lifecycle.json').write_text(json.dumps(outcome, indent=2) + '\n')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Platform launch failed: {error}', file=sys.stderr)
        sys.exit(1)
