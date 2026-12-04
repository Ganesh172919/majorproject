"""Lossless legacy repair, atomic FK checks and fail-closed unknown constraints."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from src.database_integrity import preserve_legacy_orphans


class DatabaseIntegrityTests(unittest.TestCase):
    def test_known_legacy_rows_are_backed_up_preserved_and_not_relabelled_as_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); path = root / 'synthetic.db'
            with closing(sqlite3.connect(path)) as conn:
                conn.row_factory = sqlite3.Row
                conn.execute('CREATE TABLE claims(id INTEGER PRIMARY KEY)')
                for table in ('evaluations', 'adjudication_audits'):
                    conn.execute('CREATE TABLE ' + table + '(id INTEGER PRIMARY KEY,claim_id INTEGER NOT NULL, note TEXT, FOREIGN KEY(claim_id) REFERENCES claims(id))')
                    conn.execute('INSERT INTO ' + table + " VALUES (1,42,'synthetic preserved evidence')")
                conn.commit(); conn.execute('PRAGMA foreign_keys=ON')
                result = preserve_legacy_orphans(conn, path, root / 'backups')
                self.assertEqual(result['quarantined'], 2)
                self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
                self.assertEqual(conn.execute('SELECT count(*) FROM claims').fetchone()[0], 0)
                rows = conn.execute('SELECT payload_json FROM legacy_orphan_records').fetchall()
                self.assertEqual(len(rows), 2)
                for row in rows:
                    self.assertEqual(json.loads(row[0]), {'id': 1, 'claim_id': 42, 'note': 'synthetic preserved evidence'})
                with closing(sqlite3.connect(result['backup'])) as old:
                    self.assertEqual(len(old.execute('PRAGMA foreign_key_check').fetchall()), 2)
                    self.assertEqual(old.execute('SELECT count(*) FROM evaluations').fetchone()[0], 1)
                self.assertEqual(preserve_legacy_orphans(conn, path, root / 'backups'), {'quarantined': 0})

    def test_unknown_foreign_key_problem_does_not_modify_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.db'
            with closing(sqlite3.connect(path)) as conn:
                conn.row_factory = sqlite3.Row
                conn.execute('CREATE TABLE users(id INTEGER PRIMARY KEY)')
                conn.execute('CREATE TABLE other(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id))')
                conn.execute('INSERT INTO other VALUES (1,999)'); conn.commit()
                with self.assertRaisesRegex(RuntimeError, 'Unrecognised'):
                    preserve_legacy_orphans(conn, path, Path(directory) / 'backups')
                self.assertEqual(conn.execute('SELECT count(*) FROM other').fetchone()[0], 1)


if __name__ == '__main__': unittest.main()
