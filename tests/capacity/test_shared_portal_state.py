"""Worker-independent SQLite state, session migration, pagination and FK checks."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
import multiprocessing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import threading

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'Approch-1'))
from src import database as db, runtime_state as state


def worker(job):
    path, action, value = job
    db.DATABASE_PATH = path
    if action == 'session':
        user = db.get_user_by_token(value)
        return user['username'] if user else None
    if action == 'attempt':
        attempt, blocked = state.reserve_login(value)
        return bool(attempt), blocked
    if action == 'cooldown':
        return state.cooldown_remaining(value)


def provider_worker(path, url, queue):
    db.DATABASE_PATH = path
    from src.provider_runtime import provider_post, REQUEST_USER_ID
    from src import privacy
    with closing(db.get_connection()) as conn:
        user_id = conn.execute("SELECT id FROM users WHERE username='fixture_user'").fetchone()[0]
    privacy.change_cloud_consent(user_id, True, privacy.PRIVACY_NOTICE_VERSION)
    REQUEST_USER_ID.set(user_id)
    reply = provider_post(url, json={'model': 'local-fixture'}, timeout=2)
    queue.put((os.getpid(), reply.status_code, getattr(reply, 'hf_local_reason', None)))


class SharedPortalState(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous_path = db.DATABASE_PATH
        db.DATABASE_PATH = str(Path(self.temp.name)/'disposable.db')
        db.init_db()
        self.user = db.create_user_account('fixture_user', 'Fixture User', 'fixture@example.invalid', 'FixtureOnly123!', sign_in=False)

    def tearDown(self):
        db.DATABASE_PATH = self.previous_path
        self.temp.cleanup()

    def pool(self):
        return ProcessPoolExecutor(max_workers=2, mp_context=multiprocessing.get_context('spawn'))

    def test_two_independent_sessions_survive_fifty_cross_process_lookups(self):
        a = db.start_user_session(self.user['id'])['session_token']
        b = db.start_user_session(self.user['id'])['session_token']
        with self.pool() as pool:
            results = list(pool.map(worker, [(db.DATABASE_PATH,'session',token) for token in [a,b]*25]))
        self.assertEqual(results, ['fixture_user']*50)
        db.invalidate_session(a)
        self.assertIsNone(db.get_user_by_token(a))
        self.assertIsNotNone(db.get_user_by_token(b))
        c = db.start_user_session(self.user['id'])['session_token']
        state.sign_out_other_sessions(self.user['id'],db.hash_session_token(b))
        self.assertIsNone(db.get_user_by_token(c))
        self.assertIsNotNone(db.get_user_by_token(b))
        with closing(db.get_connection()) as conn:
            self.assertIsNone(conn.execute('SELECT session_token FROM users WHERE id=?',(self.user['id'],)).fetchone()[0])
            row=conn.execute('SELECT token_hash,expires_at_utc FROM user_sessions').fetchone()
            self.assertEqual(row[0],db.hash_session_token(b))
            self.assertEqual(datetime.fromisoformat(row[1]).utcoffset(),timedelta(0))

    def test_failed_login_cap_is_atomic_across_processes(self):
        with self.pool() as pool:
            outcomes=list(pool.map(worker,[(db.DATABASE_PATH,'attempt','192.0.2.1|fixture')]*12))
        self.assertEqual(sum(allowed for allowed,_ in outcomes),5)
        self.assertTrue(all(wait>0 for allowed,wait in outcomes if not allowed))
        attempt,wait=state.reserve_login('192.0.2.2|other')
        state.finish_login(attempt,True)
        with closing(db.get_connection()) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM login_failures').fetchone()[0],5)

    def test_mock_http_429_in_one_worker_blocks_network_in_another(self):
        calls = []
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length', '0')))
                calls.append(1)
                self.send_response(429)
                self.send_header('Retry-After', '30')
                self.end_headers()
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        context = multiprocessing.get_context('spawn')
        queue = context.Queue()
        outcomes = []
        try:
            for _ in range(2):
                process = context.Process(target=provider_worker, args=(db.DATABASE_PATH, f'http://127.0.0.1:{server.server_port}/fixture', queue))
                process.start()
                outcomes.append(queue.get(timeout=30))
                process.join(timeout=30)
                self.assertEqual(process.exitcode, 0)
            self.assertNotEqual(outcomes[0][0], outcomes[1][0])
            self.assertEqual([v[1] for v in outcomes], [429, 429])
            self.assertIn('Shared provider cooldown', outcomes[1][2])
            self.assertEqual(len(calls), 1)
        finally:
            server.shutdown()
            server.server_close()
            queue.close()

    def test_cooldown_and_cache_are_shared_and_exact(self):
        state.set_cooldown('fixture-provider/model',30,'rate_limited')
        with self.pool() as pool:
            remaining=list(pool.map(worker,[(db.DATABASE_PATH,'cooldown','fixture-provider/model')]*2))
        self.assertTrue(all(0<v<=30 for v in remaining))
        packet={'amount':1250,'flags':['fixture']}
        key=state.cache_key(packet,'model','en-IN')
        self.assertNotEqual(key,state.cache_key(packet,'model','hi-IN'))
        self.assertNotEqual(key,state.cache_key({**packet,'amount':1251},'model','en-IN'))
        state.cache_response(key,'model','en-IN',{'probability':.2},60)
        self.assertEqual(state.cached_response(key,60),{'probability':.2})
        with closing(db.get_connection()) as conn,conn:
            conn.execute('UPDATE llm_cache SET created_at_utc=0')
        self.assertIsNone(state.cached_response(key,60))

    def test_wal_fk_telemetry_and_indexed_history(self):
        with closing(db.get_connection()) as conn:
            self.assertEqual(conn.execute('PRAGMA journal_mode').fetchone()[0],'wal')
            self.assertEqual(conn.execute('PRAGMA foreign_keys').fetchone()[0],1)
            self.assertEqual(conn.execute('PRAGMA busy_timeout').fetchone()[0],30000)
            self.assertEqual(conn.execute('PRAGMA synchronous').fetchone()[0],1)
        for n in range(205):
            state.record_telemetry(self.user['id'],dict(request_id=f'fixture-{n}',timestamp=state.utc_now(),method='POST',path='/api/cases/{case_id}',status=200,latency_ms=1))
        records=state.read_telemetry(self.user['id'])
        self.assertEqual(len(records),200);self.assertEqual(records[0]['request_id'],'fixture-5')
        ids=[db.save_claim({'claim_reference':f'FIXTURE-{n}'},user_id=self.user['id']) for n in range(5)]
        first=db.get_claims_by_user(self.user['id'],2)
        second=db.get_claims_by_user(self.user['id'],2,before_id=first[-1]['id'])
        self.assertEqual([c['id'] for c in first+second],list(reversed(ids))[:4])
        db.save_evaluation(ids[0],'FixtureModel',.1,0,.5,1)
        self.assertEqual(db.save_claim({'claim_reference':'FIXTURE-0'},user_id=self.user['id']),ids[0])
        with closing(db.get_connection()) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM evaluations WHERE claim_id=?',(ids[0],)).fetchone()[0],1)
            plan=' '.join(str(tuple(row)) for row in conn.execute('EXPLAIN QUERY PLAN SELECT id FROM claims WHERE user_id=? AND is_mock_sample=0 AND id<? ORDER BY id DESC LIMIT 50',(self.user['id'],999999)))
            self.assertIn('idx_claims_user_page',plan)

    def test_legacy_session_migrates_once_without_resurrection(self):
        legacy_path=Path(self.temp.name)/'legacy.db'
        token='legacy-fixture-token'
        with closing(sqlite3.connect(legacy_path)) as conn,conn:
            conn.execute('''CREATE TABLE users(id INTEGER PRIMARY KEY,username TEXT UNIQUE,full_name TEXT,role TEXT,email TEXT,password_hash TEXT,session_token TEXT,session_expires_at TEXT,last_login TEXT)''')
            conn.execute('INSERT INTO users VALUES (1,?,?,?,?,?,?,?,?)',('legacy','Fixture','Test','fixture@example.invalid',None,db.hash_session_token(token),(datetime.now()+timedelta(hours=1)).isoformat(),None))
        db.DATABASE_PATH=str(legacy_path)
        db.init_db();self.assertEqual(db.get_user_by_token(token)['username'],'legacy')
        db.invalidate_session(token);db.init_db()
        self.assertIsNone(db.get_user_by_token(token))


if __name__ == '__main__':
    unittest.main(verbosity=2)
