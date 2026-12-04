"""Research-demo privacy controls. No claim of statutory compliance.

Only de-identified evidence summaries may leave the device, with current
account consent. The notice remains a draft until its faculty owner approves it.
"""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from uuid import uuid4

from .database import get_connection, verify_password
from .config import INR_PER_MODEL_UNIT

DATA_RETENTION_DAYS = int(os.getenv('DATA_RETENTION_DAYS', '365'))
if not 1 <= DATA_RETENTION_DAYS <= 36500:
    raise ValueError('DATA_RETENTION_DAYS must be between 1 and 36500')
PRIVACY_NOTICE_VERSION = os.getenv('PRIVACY_NOTICE_VERSION', 'research-demo-2026-12-02-draft')
GRIEVANCE_CONTACT_EMAIL = os.getenv('GRIEVANCE_CONTACT_EMAIL', '').strip()
if GRIEVANCE_CONTACT_EMAIL and ('@' not in GRIEVANCE_CONTACT_EMAIL or any(c in GRIEVANCE_CONTACT_EMAIL for c in '\r\n')):
    raise ValueError('GRIEVANCE_CONTACT_EMAIL must be an email address')
PURPOSES = ('account_history', 'cloud_summary', 'adult_declaration')


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def initialize(conn):
    conn.execute('''CREATE TABLE IF NOT EXISTS consent_records (
        id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        purpose TEXT NOT NULL, granted INTEGER NOT NULL, notice_version TEXT NOT NULL,
        language TEXT NOT NULL, created_at_utc TEXT NOT NULL, withdrawn_at_utc TEXT)''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_consent_user_purpose ON consent_records(user_id,purpose,id DESC)')
    conn.execute('''CREATE TABLE IF NOT EXISTS security_events (
        id INTEGER PRIMARY KEY, user_id INTEGER, event TEXT NOT NULL, created_at_utc TEXT NOT NULL)''')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_security_time ON security_events(created_at_utc)')
    conn.execute('''CREATE TABLE IF NOT EXISTS erasure_receipts (
        receipt_id TEXT PRIMARY KEY, created_at_utc TEXT NOT NULL, reason TEXT NOT NULL)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS privacy_maintenance (
        name TEXT PRIMARY KEY, last_run_utc TEXT NOT NULL)''')


def security_event(event, user_id=None):
    # No identifiers, IPs, message text, claim content or credentials in events.
    if event not in ('login_success', 'login_failed', 'logout', 'registration', 'erasure'):
        raise ValueError('Unknown security event')
    with closing(get_connection()) as conn, conn:
        conn.execute('INSERT INTO security_events(user_id,event,created_at_utc) VALUES (?,?,?)', (user_id, event, utc_now()))


def record_registration_consents(conn, user_id, choices):
    now = utc_now()
    for purpose in PURPOSES:
        conn.execute('INSERT INTO consent_records(user_id,purpose,granted,notice_version,language,created_at_utc) VALUES (?,?,?,?,?,?)',
            (user_id, purpose, int(bool(choices[purpose])), choices['notice_version'], 'en-IN', now))


def consent_status(user_id):
    with closing(get_connection()) as conn:
        rows = conn.execute('SELECT * FROM consent_records WHERE user_id=? ORDER BY id DESC', (user_id,)).fetchall()
    status = {purpose: False for purpose in PURPOSES}
    seen = set()
    for row in rows:
        if row['purpose'] not in seen:
            status[row['purpose']] = bool(row['granted']) and row['withdrawn_at_utc'] is None
            seen.add(row['purpose'])
    return status


def has_cloud_consent(user_id):
    if user_id is None:
        return False
    try:
        return consent_status(user_id)['cloud_summary']
    except Exception:
        return False  # Consent state failure must never enable a cloud call.


def change_cloud_consent(user_id, granted, version):
    if version != PRIVACY_NOTICE_VERSION:
        raise ValueError('The privacy notice changed. Reload it before choosing consent.')
    now = utc_now()
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        if not granted:
            conn.execute("UPDATE consent_records SET withdrawn_at_utc=? WHERE user_id=? AND purpose='cloud_summary' AND granted=1 AND withdrawn_at_utc IS NULL", (now, user_id))
        conn.execute('INSERT INTO consent_records(user_id,purpose,granted,notice_version,language,created_at_utc,withdrawn_at_utc) VALUES (?,?,?,?,?,?,?)',
            (user_id, 'cloud_summary', int(granted), version, 'en-IN', now, None if granted else now))
    return consent_status(user_id)


def notice():
    return {'version': PRIVACY_NOTICE_VERSION, 'language': 'en-IN', 'status': 'draft_pending_faculty_review',
        'grievance_contact_email': GRIEVANCE_CONTACT_EMAIL or None, 'retention_days': DATA_RETENTION_DAYS,
        'security_log_days': 365, 'cloud_default': 'off', 'notice_approved': False}


def _exists(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _erase_cases(conn, predicate, params):
    if _exists(conn, 'review_cases'):
        conn.execute('DELETE FROM case_events WHERE case_id IN (SELECT id FROM review_cases WHERE ' + predicate + ')', params)
        conn.execute('DELETE FROM review_cases WHERE ' + predicate, params)


def _erase_claims(conn, predicate, params):
    query = 'SELECT id FROM claims WHERE is_mock_sample=0 AND (' + predicate + ')'
    _erase_cases(conn, 'claim_id IN (' + query + ')', params)
    for table in ('evaluations', 'adjudication_audits'):
        conn.execute('DELETE FROM ' + table + ' WHERE claim_id IN (' + query + ')', params)
    if _exists(conn, 'user_chat_logs'):
        conn.execute('UPDATE user_chat_logs SET claim_id=NULL WHERE claim_id IN (' + query + ')', params)
    conn.execute('DELETE FROM claims WHERE id IN (' + query + ')', params)


def _erase_user(conn, user_id, reason):
    row = conn.execute('SELECT username,email FROM users WHERE id=?', (user_id,)).fetchone()
    if row is None:
        raise ValueError('Account not found')
    _erase_cases(conn, 'created_by=?', (user_id,))
    if _exists(conn, 'review_cases'):
        conn.execute('UPDATE review_cases SET assignee_id=NULL WHERE assignee_id=?', (user_id,))
        conn.execute('DELETE FROM case_events WHERE actor_id=?', (user_id,))
    _erase_claims(conn, 'user_id=?', (user_id,))
    # Benchmark artifacts are retained; detach their historical owner FK.
    conn.execute('UPDATE claims SET user_id=NULL WHERE user_id=? AND is_mock_sample IN (1,2)', (user_id,))
    for table in ('user_chat_logs', 'document_fingerprints', 'request_telemetry', 'user_sessions', 'consent_records'):
        if _exists(conn, table): conn.execute('DELETE FROM ' + table + ' WHERE user_id=?', (user_id,))
    conn.execute("DELETE FROM login_failures WHERE substr(key,instr(key,'|')+1) IN (?,?)", (row['username'], row['email']))
    conn.execute('UPDATE security_events SET user_id=NULL WHERE user_id=?', (user_id,))
    # Exact-packet summaries have no user FK; clear the bounded rebuildable cache.
    conn.execute('DELETE FROM llm_cache')
    conn.execute('DELETE FROM users WHERE id=?', (user_id,))
    receipt = uuid4().hex
    now = utc_now()
    conn.execute('INSERT INTO erasure_receipts VALUES (?,?,?)', (receipt, now, reason))
    conn.execute("INSERT INTO security_events(user_id,event,created_at_utc) VALUES (NULL,'erasure',?)", (now,))
    return receipt


def erase_account(user_id, password):
    with closing(get_connection()) as conn:
        row = conn.execute('SELECT password_hash FROM users WHERE id=?', (user_id,)).fetchone()
    # Password work happens outside the writer transaction.
    if row is None or not verify_password(password, row['password_hash']):
        raise PermissionError('Password confirmation failed')
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        return _erase_user(conn, user_id, 'account_request')


def correct_profile(user_id, full_name, email):
    name, address = full_name.strip(), email.strip().lower()
    if not 2 <= len(name) <= 120 or not 5 <= len(address) <= 160 or '@' not in address or any(c in address for c in '\r\n'):
        raise ValueError('Enter a valid name and email address')
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM users WHERE email=? AND id<>?', (address, user_id)).fetchone():
            raise ValueError('That email address is already in use')
        conn.execute('UPDATE users SET full_name=?,email=? WHERE id=?', (name, address, user_id))


def export_account(user_id):
    """Export stored records with explicit source units; never password/session hashes."""
    with closing(get_connection()) as conn:
        conn.execute('BEGIN')
        account = conn.execute('SELECT id,username,full_name,email,role,created_at,last_login FROM users WHERE id=?', (user_id,)).fetchone()
        output = {'account': dict(account), 'exported_at_utc': utc_now(),
                  'stored_money_units': 'Frozen dataset units; multiply amounts by inr_per_model_unit for INR',
                  'inr_per_model_unit': INR_PER_MODEL_UNIT}
        for table in ('claims', 'consent_records', 'user_chat_logs', 'document_fingerprints', 'request_telemetry', 'security_events'):
            if _exists(conn, table):
                clause = 'user_id=?' + (' AND is_mock_sample=0' if table == 'claims' else '')
                output[table] = [dict(row) for row in conn.execute('SELECT * FROM ' + table + ' WHERE ' + clause, (user_id,))]
        for table in ('evaluations', 'adjudication_audits'):
            output[table] = [dict(row) for row in conn.execute('SELECT * FROM ' + table + ' WHERE claim_id IN (SELECT id FROM claims WHERE user_id=? AND is_mock_sample=0)', (user_id,))]
        output['sessions'] = [dict(row) for row in conn.execute('SELECT id,created_at_utc,expires_at_utc,last_seen_at_utc FROM user_sessions WHERE user_id=?', (user_id,))]
        if _exists(conn, 'review_cases'):
            output['review_cases'] = [dict(row) for row in conn.execute('SELECT * FROM review_cases WHERE created_by=?', (user_id,))]
            output['case_events'] = [dict(row) for row in conn.execute('SELECT * FROM case_events WHERE actor_id=? OR case_id IN (SELECT id FROM review_cases WHERE created_by=?)', (user_id, user_id))]
        for table in ('prevention_claims','prevention_runs','prevention_reviews','prevention_events'):
            if _exists(conn,table):output[table]=[dict(row) for row in conn.execute('SELECT * FROM '+table+' WHERE user_id=?',(user_id,))]
        output['prevention_money_units']='INR, stored as exact decimal strings; separate from frozen model units'
        conn.rollback()
    return output


def run_retention(*, now=None, force=False):
    current = now or datetime.now(timezone.utc)
    cutoff = (current - timedelta(days=DATA_RETENTION_DAYS)).isoformat()
    security_cutoff = (current - timedelta(days=365)).isoformat()
    from .database import DEMO_ACCOUNT_NAMES
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        previous = conn.execute("SELECT last_run_utc FROM privacy_maintenance WHERE name='daily'").fetchone()
        if previous and not force and (current - datetime.fromisoformat(previous[0])).total_seconds() < 86400:
            return {'ran': False}
        users = conn.execute('SELECT id,username FROM users WHERE datetime(COALESCE(last_login,created_at)) < datetime(?)', (cutoff,)).fetchall()
        erased = 0
        for user in users:
            if user['username'] not in DEMO_ACCOUNT_NAMES:
                _erase_user(conn, user['id'], 'inactivity'); erased += 1
        _erase_claims(conn, 'datetime(created_at)<datetime(?)', (cutoff,))
        _erase_cases(conn, 'datetime(created_at)<datetime(?)', (cutoff,))
        # Run deletion cascades to its case timeline. Account erasure cascades
        # all four tables through their owner foreign keys.
        for table in ('prevention_runs','prevention_claims'):
            if _exists(conn,table):conn.execute('DELETE FROM '+table+' WHERE datetime(created_at)<datetime(?)',(cutoff,))
        for table in ('evaluations', 'adjudication_audits'):
            conn.execute('DELETE FROM ' + table + ' WHERE datetime(created_at)<datetime(?) AND claim_id IN (SELECT id FROM claims WHERE is_mock_sample=0)', (cutoff,))
        for table in ('user_chat_logs', 'document_fingerprints'):
            if _exists(conn, table): conn.execute('DELETE FROM ' + table + ' WHERE datetime(created_at)<datetime(?)', (cutoff,))
        conn.execute('DELETE FROM request_telemetry WHERE datetime(ts_utc)<datetime(?)', (cutoff,))
        conn.execute('DELETE FROM login_failures WHERE failed_at_utc<?', (current.timestamp() - 600,))
        conn.execute('DELETE FROM security_events WHERE datetime(created_at_utc)<datetime(?)', (security_cutoff,))
        conn.execute('DELETE FROM erasure_receipts WHERE datetime(created_at_utc)<datetime(?)', (security_cutoff,))
        conn.execute("INSERT INTO privacy_maintenance VALUES ('daily',?) ON CONFLICT(name) DO UPDATE SET last_run_utc=excluded.last_run_utc", (current.isoformat(),))
    return {'ran': True, 'inactive_accounts_erased': erased}
