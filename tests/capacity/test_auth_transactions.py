"""Password work must release SQLite readers and reject stale credentials."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Approch-1'))
from src import database as db


class AuthTransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.previous=db.DATABASE_PATH
        db.DATABASE_PATH=str(Path(self.temp.name)/'disposable.db')
        db.init_db()
        self.user=db.create_user_account('transaction_fixture','Synthetic Transaction Fixture','transaction@example.invalid','FixtureOnly123!',sign_in=False)

    def tearDown(self):
        db.DATABASE_PATH=self.previous
        self.temp.cleanup()

    def test_lookup_connection_is_closed_before_real_password_work(self):
        connections=[];original_connection=db.get_connection;original_verify=db.verify_password
        def connection():
            conn=original_connection();connections.append(conn);return conn
        def verify(password,encoded):
            with self.assertRaises(sqlite3.ProgrammingError):connections[0].execute('SELECT 1')
            return original_verify(password,encoded)
        with patch.object(db,'get_connection',side_effect=connection),patch.object(db,'verify_password',side_effect=verify):
            result=db.authenticate_user('transaction_fixture','FixtureOnly123!')
        self.assertEqual(result['id'],self.user['id'])
        self.assertNotIn('password_hash',result)
        self.assertNotIn('expected_password_hash',result)

    def test_password_changed_during_verification_cannot_issue_a_session(self):
        newer=db.hash_password('ChangedFixtureOnly123!')
        def changed(password,encoded):
            with closing(db.get_connection()) as conn,conn:
                conn.execute('UPDATE users SET password_hash=? WHERE id=?',(newer,self.user['id']))
            return True  # The old lookup verified before a concurrent credential change.
        with patch.object(db,'verify_password',side_effect=changed):
            self.assertIsNone(db.authenticate_user('transaction_fixture','FixtureOnly123!'))
        with closing(db.get_connection()) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM user_sessions WHERE user_id=?',(self.user['id'],)).fetchone()[0],0)
            self.assertEqual(conn.execute('SELECT password_hash FROM users WHERE id=?',(self.user['id'],)).fetchone()[0],newer)


if __name__=='__main__':unittest.main()
