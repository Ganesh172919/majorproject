"""Small SQLite transactions for state shared by independent portal workers.

No provider packets, credentials, raw addresses or claim bodies are logged here.
Wall-clock UTC is used for cross-process expiry; monotonic clocks are process-local.
"""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import re
import time


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def connection():
    from .database import get_connection
    return get_connection()


def initialize(conn):
    statements = [
        '''CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at_utc TEXT NOT NULL)''',
        '''CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE, created_at_utc TEXT NOT NULL, expires_at_utc TEXT NOT NULL,
            last_seen_at_utc TEXT NOT NULL, user_agent_hash TEXT)''',
        'CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)',
        'CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON user_sessions(expires_at_utc)',
        '''CREATE TABLE IF NOT EXISTS login_failures (
            id INTEGER PRIMARY KEY, key TEXT NOT NULL, failed_at_utc REAL NOT NULL)''',
        'CREATE INDEX IF NOT EXISTS idx_login_key_time ON login_failures(key, failed_at_utc)',
        'CREATE INDEX IF NOT EXISTS idx_login_time ON login_failures(failed_at_utc)',
        '''CREATE TABLE IF NOT EXISTS request_telemetry (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            request_id TEXT NOT NULL, ts_utc TEXT NOT NULL, method TEXT NOT NULL,
            route_pattern TEXT NOT NULL, status INTEGER NOT NULL, latency_ms REAL NOT NULL)''',
        'CREATE INDEX IF NOT EXISTS idx_telemetry_user_id ON request_telemetry(user_id, id DESC)',
        '''CREATE TABLE IF NOT EXISTS provider_state (
            provider_model TEXT PRIMARY KEY, cooldown_until_utc REAL NOT NULL, reason TEXT NOT NULL)''',
        '''CREATE TABLE IF NOT EXISTS llm_cache (
            key_sha256 TEXT PRIMARY KEY, model TEXT NOT NULL, language TEXT NOT NULL,
            response_json TEXT NOT NULL, created_at_utc REAL NOT NULL)''',
        'CREATE INDEX IF NOT EXISTS idx_llm_cache_time ON llm_cache(created_at_utc)',
        'CREATE INDEX IF NOT EXISTS idx_claims_user_page ON claims(user_id, is_mock_sample, id DESC)',
        'CREATE INDEX IF NOT EXISTS idx_audits_claim_page ON adjudication_audits(claim_id, id DESC)',
    ]
    for sql in statements:
        conn.execute(sql)
    if not conn.execute("SELECT 1 FROM schema_migrations WHERE name='sessions_v1'").fetchone():
        now = utc_now()
        for row in conn.execute('SELECT id, session_token, session_expires_at, last_login FROM users WHERE session_token IS NOT NULL').fetchall():
            digest = row['session_token']
            if not re.fullmatch(r'[0-9a-f]{64}', digest or ''):
                continue
            try:
                expiry = datetime.fromisoformat(row['session_expires_at'])
                # Old code used local datetime.now(); only that legacy column is local.
                if expiry.tzinfo is None:
                    expiry = expiry.astimezone()
                expiry = expiry.astimezone(timezone.utc).isoformat(timespec='seconds')
            except (ValueError, TypeError):
                continue
            if expiry > now:
                conn.execute('''INSERT OR IGNORE INTO user_sessions
                    (user_id,token_hash,created_at_utc,expires_at_utc,last_seen_at_utc) VALUES (?,?,?,?,?)''',
                    (row['id'], digest, now, expiry, now))
        conn.execute("INSERT INTO schema_migrations VALUES ('sessions_v1', ?)", (now,))


def insert_session(conn, user_id, digest, expires, user_agent=None):
    now = utc_now()
    agent_hash = hashlib.sha256(user_agent.encode()).hexdigest() if user_agent else None
    conn.execute('''INSERT INTO user_sessions
        (user_id,token_hash,created_at_utc,expires_at_utc,last_seen_at_utc,user_agent_hash) VALUES (?,?,?,?,?,?)''',
        (user_id, digest, now, expires, now, agent_hash))


def sign_out_other_sessions(user_id, current_digest):
    with closing(connection()) as conn, conn:
        conn.execute('DELETE FROM user_sessions WHERE user_id=? AND token_hash<>?', (user_id, current_digest))


def reserve_login(key, limit=5, window=600):
    """Reserve an attempt before hashing, so simultaneous failures cannot bypass the cap."""
    digest = hashlib.sha256(key.encode()).hexdigest()
    now = time.time()
    with closing(connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('DELETE FROM login_failures WHERE failed_at_utc < ?', (now-window,))
        row = conn.execute('SELECT COUNT(*), MIN(failed_at_utc) FROM login_failures WHERE key=?', (digest,)).fetchone()
        if row[0] >= limit:
            return None, max(1, int(window-(now-row[1]))+1)
        attempt = conn.execute('INSERT INTO login_failures(key,failed_at_utc) VALUES (?,?)', (digest,now)).lastrowid
        return attempt, 0


def finish_login(attempt, succeeded):
    if succeeded:
        with closing(connection()) as conn, conn:
            conn.execute('DELETE FROM login_failures WHERE id=?', (attempt,))


def record_telemetry(user_id, record):
    with closing(connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('''INSERT INTO request_telemetry
            (user_id,request_id,ts_utc,method,route_pattern,status,latency_ms) VALUES (?,?,?,?,?,?,?)''',
            (user_id,record['request_id'],record['timestamp'],record['method'],record['path'],record['status'],record['latency_ms']))
        conn.execute('''DELETE FROM request_telemetry WHERE user_id=? AND id NOT IN
            (SELECT id FROM request_telemetry WHERE user_id=? ORDER BY id DESC LIMIT 200)''', (user_id,user_id))


def read_telemetry(user_id):
    with closing(connection()) as conn:
        rows = conn.execute('''SELECT request_id,ts_utc AS timestamp,method,route_pattern AS path,status,latency_ms
            FROM request_telemetry WHERE user_id=? ORDER BY id DESC LIMIT 200''', (user_id,)).fetchall()
        return [dict(row) for row in reversed(rows)]


def cooldown_remaining(provider_model):
    with closing(connection()) as conn:
        row = conn.execute('SELECT cooldown_until_utc FROM provider_state WHERE provider_model=?', (provider_model,)).fetchone()
    return max(0., row[0]-time.time()) if row else 0.


def set_cooldown(provider_model, seconds, reason):
    until = time.time()+max(0., seconds)
    with closing(connection()) as conn, conn:
        conn.execute('''INSERT INTO provider_state VALUES (?,?,?) ON CONFLICT(provider_model) DO UPDATE SET
            cooldown_until_utc=MAX(provider_state.cooldown_until_utc, excluded.cooldown_until_utc), reason=excluded.reason''',
            (provider_model,until,reason[:100]))


def cache_key(packet, model, language):
    return hashlib.sha256(json.dumps([model,language,packet],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def cached_response(key, ttl):
    with closing(connection()) as conn:
        row = conn.execute('SELECT response_json FROM llm_cache WHERE key_sha256=? AND created_at_utc>=?', (key,time.time()-ttl)).fetchone()
    return json.loads(row[0]) if row else None


def cache_response(key, model, language, response, ttl):
    encoded = json.dumps(response,allow_nan=False,separators=(',',':'))
    with closing(connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('DELETE FROM llm_cache WHERE created_at_utc<?', (time.time()-ttl,))
        conn.execute('INSERT OR REPLACE INTO llm_cache VALUES (?,?,?,?,?)', (key,model,language,encoded,time.time()))
