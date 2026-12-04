"""Preserve legacy orphan evidence without inventing its missing claim parents.

Only the two known legacy claim-child tables are eligible. Unknown FK failures
stop startup for operator investigation. Source databases are backed up first.
Quarantined content is private and has no public retrieval endpoint.
"""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
KNOWN = {'evaluations': 'claims', 'adjudication_audits': 'claims'}


def preserve_legacy_orphans(conn, database_path, backup_root=None):
    violations = conn.execute('PRAGMA foreign_key_check').fetchall()
    if not violations:
        return {'quarantined': 0}
    if any(row[0] not in KNOWN or row[2] != KNOWN[row[0]] or row[3] != 0 for row in violations):
        raise RuntimeError('Unrecognised foreign-key violation; preserve the database and investigate before startup')
    folder = Path(backup_root or ROOT / '.build/db-backups') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ-integrity')
    folder.mkdir(parents=True)
    source = Path(database_path).resolve()
    snapshot = folder / source.name
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as reader, closing(sqlite3.connect(snapshot)) as writer:
        reader.backup(writer)
    snapshot_sha = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    count = 0
    try:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute('''CREATE TABLE IF NOT EXISTS legacy_orphan_records (
            source_table TEXT NOT NULL, source_id INTEGER NOT NULL, missing_claim_id INTEGER NOT NULL,
            payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, captured_at_utc TEXT NOT NULL,
            backup_sha256 TEXT NOT NULL, reason TEXT NOT NULL,
            PRIMARY KEY(source_table,source_id,payload_sha256))''')
        for table in KNOWN:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
                continue
            rows = conn.execute('SELECT * FROM ' + table + ' WHERE claim_id NOT IN (SELECT id FROM claims)').fetchall()
            for row in rows:
                payload = json.dumps(dict(row), sort_keys=True, allow_nan=False)
                digest = hashlib.sha256(payload.encode()).hexdigest()
                conn.execute('INSERT OR IGNORE INTO legacy_orphan_records VALUES (?,?,?,?,?,?,?,?)',
                    (table, row['id'], row['claim_id'], payload, digest, datetime.now(timezone.utc).isoformat(),
                     snapshot_sha, 'Legacy child record has no claim parent; ownership/context cannot be inferred'))
            conn.execute('DELETE FROM ' + table + ' WHERE claim_id NOT IN (SELECT id FROM claims)')
            count += len(rows)
        if conn.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Database still has foreign-key violations; quarantine transaction rolled back')
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {'quarantined': count, 'backup': str(snapshot), 'backup_sha256': snapshot_sha}
