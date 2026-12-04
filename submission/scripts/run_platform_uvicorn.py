"""Uvicorn CLI with safe Windows SIGBREAK restoration, including spawned workers.

Uvicorn restores and re-raises captured signals after draining. The Windows C
runtime default for SIGBREAK can terminate with code 3 after a successful drain.
A Python no-op original handler avoids that terminal side effect. Uvicorn still
installs its own shutdown handler while serving. No HTTP behavior is changed.
"""
import os
import signal
import argparse
from pathlib import Path
import sys
import threading

if os.name == 'nt':
    signal.signal(signal.SIGBREAK, lambda *_: None)

if __name__ == '__main__':
    import uvicorn
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app')
    parser.add_argument('--app-dir', required=True)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--timeout-worker-healthcheck', type=int, default=60)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(args.app_dir).resolve()))
    settings = dict(host=args.host, port=args.port, workers=args.workers,
                    timeout_worker_healthcheck=args.timeout_worker_healthcheck, timeout_graceful_shutdown=15, access_log=False)
    stop_path = os.getenv('PLATFORM_SHUTDOWN_FILE')
    if args.workers > 1 or not stop_path:
        uvicorn.run(args.app, **settings)
    else:
        server = uvicorn.Server(uvicorn.Config(args.app, **settings))
        stopped = threading.Event()
        def watch():
            while not stopped.wait(.2):
                if Path(stop_path).exists():
                    server.should_exit = True
                    return
        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        try:
            server.run()
        finally:
            stopped.set()
            thread.join(timeout=1)
