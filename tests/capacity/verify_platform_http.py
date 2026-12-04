"""Live checks against an explicitly selected disposable platform database.

Reports contain aggregates only. Never print the fixture password or cookies.
Run the platform with -Demo for this verification; providers must be disabled.
"""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path
import statistics
import secrets
import time
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parents[2]


async def verify(args):
    fixture = json.loads(args.fixture.read_text())
    assert fixture['disposable'] and Path(fixture['db']).resolve() != (ROOT/'Approch-1/database/claims_decision.db').resolve()
    urls = json.loads(args.service_urls.read_text()) if args.service_urls else {'portal':[args.portal], 'ml':[args.ml]}
    portals = urls['portal']
    assert len(portals)==args.portal_workers, 'Portal origin pool does not match the explicitly selected worker count'
    for origin in [args.gateway, *portals, *urls['ml']]:
        assert urlparse(origin).hostname in ('127.0.0.1', 'localhost', '::1')
    report = {'checks': [], 'database': 'disposable 1000-account fixture', 'cloud_requests': 0}

    async def check(name, operation):
        started = time.perf_counter()
        try:
            detail = await operation()
            report['checks'].append({'name': name, 'passed': True, 'detail': detail, 'duration_s': round(time.perf_counter()-started, 3)})
        except Exception as exc:
            report['checks'].append({'name': name, 'passed': False, 'error_type': type(exc).__name__, 'error': str(exc)[:200]})
        print(name, 'PASS' if report['checks'][-1]['passed'] else 'FAIL', flush=True)

    async def worker_health():
        result = {}
        async with httpx.AsyncClient(limits=httpx.Limits(max_keepalive_connections=0)) as client:
            for service, path in [('portal', '/api/health'), ('ml', '/health/ready')]:
                origins = urls[service]
                replies = await asyncio.gather(*(client.get(origins[i % len(origins)]+path) for i in range(50)))
                assert all(r.status_code == 200 for r in replies)
                pids = {r.json()['worker_pid'] for r in replies}
                expected=args.portal_workers if service=='portal' else 2
                assert len(pids) == expected, f'{service}: expected {expected} ready workers, got {len(pids)}'
                result[service] = {'workers_observed': len(pids), 'requests': 50}
        return result
    await check('All configured ML and portal workers serve ready HTTP requests', worker_health)

    async def sessions():
        async with httpx.AsyncClient(base_url=args.portal, timeout=30, limits=httpx.Limits(max_keepalive_connections=0)) as client:
            turn = 0
            def route(path):
                nonlocal turn
                origin = portals[turn % len(portals)]
                turn += 1
                return origin + path
            async def login():
                r = await client.post(route('/api/auth/login'), json={'identifier': fixture['usernames'][0], 'password': fixture['password']})
                assert r.status_code == 200, f'login HTTP {r.status_code}'
                return r.cookies.get('hf_session')
            a, b = await login(), await login()
            assert a and b and a != b
            async def me(token):
                return await client.get(route('/api/auth/me'), headers={'cookie': f'hf_session={token}'})
            replies = await asyncio.gather(*(me(token) for token in [a, b]*25))
            assert all(r.status_code == 200 and r.json()['authenticated'] for r in replies)
            pids = Counter(r.headers['x-worker-pid'] for r in replies)
            assert len(pids) == args.portal_workers, 'Session checks did not reach every configured portal worker'
            assert (await client.post('/api/auth/logout', headers={'cookie': f'hf_session={a}'})).status_code == 200
            assert not (await me(a)).json()['authenticated'] and (await me(b)).json()['authenticated']
            c = await login()
            assert (await client.post('/api/auth/logout-others', headers={'cookie': f'hf_session={b}'})).status_code == 200
            assert not (await me(c)).json()['authenticated'] and (await me(b)).json()['authenticated']
            history = await client.get('/api/claims/my-history?limit=1', headers={'cookie': f'hf_session={b}'})
            assert history.status_code == 200
            return {'cross_worker_successes': len(replies), 'workers_observed': len(pids), 'logout_current_and_others': 'passed'}
    await check('Independent sessions, 50 cross-worker lookups and selective logout', sessions)

    async def throttle():
        async with httpx.AsyncClient(base_url=args.portal, timeout=30, limits=httpx.Limits(max_keepalive_connections=0)) as client:
            identifier = 'throttle_fixture_' + secrets.token_hex(6)
            replies = await asyncio.gather(*(client.post(portals[i % len(portals)]+'/api/auth/login', json={'identifier': identifier, 'password': 'IncorrectFixtureOnly!'}) for i in range(12)))
            counts = Counter(r.status_code for r in replies)
            assert counts == {401: 5, 429: 7}, f'Unexpected status counts {dict(counts)}'
            assert len({r.headers['x-worker-pid'] for r in replies}) == args.portal_workers
            demo = await client.post('/api/auth/demo', headers={'x-forwarded-for': '203.0.113.23'})
            assert demo.status_code == 403
            return {'failed_login_statuses': dict(counts), 'lan_demo_rejected': True}
    await check('Shared failed-login reservations and trusted peer handling', throttle)

    async def login_burst():
        # This isolates PBKDF/session throughput from the gateway's intentional
        # default ten logins/minute/IP admission policy. Both are tested separately.
        async with httpx.AsyncClient(base_url=args.portal, timeout=60, limits=httpx.Limits(max_connections=60, max_keepalive_connections=0)) as client:
            async def one(index):
                begin = time.perf_counter()
                r = await client.post(portals[index % len(portals)]+'/api/auth/login', json={'identifier': fixture['usernames'][index+100], 'password': fixture['password']})
                return r.status_code, (time.perf_counter()-begin)*1000
            responses = await asyncio.gather(*(one(i) for i in range(50)))
            latencies = sorted(t for _, t in responses)
            p95 = latencies[46] + .55*(latencies[47]-latencies[46])
            counts = dict(Counter(s for s, _ in responses))
            report['login_burst'] = {'statuses': counts, 'p95_ms': round(p95, 2), 'p50_ms': round(statistics.median(latencies), 2), 'target_p95_ms': 5000, 'scope': 'portal HTTP; gateway ten/minute/IP rate admission tested separately'}
            assert counts == {200: 50}, f'Login status counts {counts}'
            assert p95 < 5000, f'Portal login p95 {p95:.0f} ms exceeds proposed 5000 ms'
            return report['login_burst']
    await check('50 simultaneous real PBKDF logins meet proposed latency target', login_burst)

    async def gateway():
        async with httpx.AsyncClient(base_url=args.gateway, timeout=30) as client:
            assert (await client.get('/api/health/ready')).status_code == 200
            missing = await client.get('/api/does-not-exist', headers={'accept': 'text/html'})
            assert missing.status_code == 404 and missing.json()['error_code'] == 'NOT_FOUND'
            page = await client.get('/?tab=research')
            assert page.status_code == 200 and "script-src 'self'" in page.headers['content-security-policy']
            login = await client.post('/api/auth/login', json={'identifier': fixture['usernames'][1], 'password': fixture['password']})
            assert login.status_code == 200
            checks = await asyncio.gather(*(client.get('/api/auth/me') for _ in range(50)))
            assert all(r.status_code == 200 and r.json()['authenticated'] for r in checks)
            metrics = (await client.get('/api/metrics')).json()
            assert metrics['auth_cache']['hits'] >= 49
            return {'cached_auth_requests': 50, 'cache_hits': metrics['auth_cache']['hits']}
    await check('Production SPA, readiness, API boundary and auth cache', gateway)
    report['passed'] = sum(c['passed'] for c in report['checks'])
    report['failed'] = len(report['checks']) - report['passed']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    return int(report['failed'] > 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gateway', default='http://127.0.0.1:13000')
    parser.add_argument('--portal', default='http://127.0.0.1:18001')
    parser.add_argument('--ml', default='http://127.0.0.1:18010')
    parser.add_argument('--fixture', type=Path, required=True)
    parser.add_argument('--service-urls', type=Path)
    parser.add_argument('--portal-workers', type=int, choices=range(1,9), default=2)
    parser.add_argument('--output', type=Path, required=True)
    raise SystemExit(asyncio.run(verify(parser.parse_args())))
