"""Exercise consent, erasure and retention on disposable records; no cloud calls."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from fastapi import FastAPI
from fastapi.testclient import TestClient
import requests
from src import database as db, privacy, auth_and_chat as auth, provider_runtime as provider
from src import case_management as cases
from webapp.privacy_routes import router


class PrivacyControlsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = db.DATABASE_PATH
        db.DATABASE_PATH = str(Path(self.temp.name) / 'disposable.db')
        db.init_db(); auth._ensure_chat_table(); cases.ensure_tables()
        self.password = 'SyntheticOnly123'
        self.user = self.create('privacy_fixture')
        app = FastAPI(); app.include_router(auth.router); app.include_router(router)
        self.client = TestClient(app)
        self.assertEqual(self.client.post('/api/auth/login', json={'identifier': self.user['username'], 'password': self.password}).status_code, 200)

    def tearDown(self):
        self.client.close()
        db.DATABASE_PATH = self.previous
        self.temp.cleanup()

    def create(self, name):
        return db.create_user_account(name, 'Synthetic Reviewer', name + '@example.invalid', self.password,
            sign_in=False, consent_choices={'account_history': True, 'cloud_summary': False,
                'adult_declaration': True, 'notice_version': privacy.PRIVACY_NOTICE_VERSION})

    def claim(self, user_id, mock=0):
        return db.save_claim({'ClaimAmount': 1250, 'PatientAge': 45, 'PatientIncome': 65000}, user_id=user_id, is_mock=mock)

    def test_registration_requires_explicit_adult_account_consent_and_current_notice(self):
        packet = dict(username='new_fixture', full_name='Synthetic Reviewer', email='new@example.invalid', password=self.password)
        self.assertEqual(self.client.post('/api/auth/register', json=packet).status_code, 422)
        complete = {**packet, 'consent_account': True, 'adult_confirmed': True, 'consent_cloud': False,
                    'notice_version': privacy.PRIVACY_NOTICE_VERSION}
        self.assertEqual(self.client.post('/api/auth/register', json={**complete, 'adult_confirmed': False}).status_code, 422)
        self.assertEqual(self.client.post('/api/auth/register', json={**complete, 'notice_version': 'obsolete'}).status_code, 409)
        response = self.client.post('/api/auth/register', json=complete)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(privacy.consent_status(response.json()['user']['id']),
                         {'account_history': True, 'cloud_summary': False, 'adult_declaration': True})

    def test_provider_consent_withdrawal_precedes_cache_and_raw_images_never_leave(self):
        token = provider.REQUEST_USER_ID.set(self.user['id'])
        response = requests.Response(); response.status_code = 200; response._content = b'{"fixture":"valid"}'
        try:
            with patch.object(provider.requests, 'post', return_value=response) as post:
                self.assertEqual(provider.provider_post('https://fixture.invalid/models/fake', json={'state': 'aggregate'}).status_code, 403)
                post.assert_not_called()
                privacy.change_cloud_consent(self.user['id'], True, privacy.PRIVACY_NOTICE_VERSION)
                accepted = provider.provider_post('https://fixture.invalid/models/fake', json={'state': 'aggregate'})
                self.assertEqual(accepted.status_code, 200); provider.accept_response(accepted)
                self.assertTrue(provider.provider_post('https://fixture.invalid/models/fake', json={'state': 'aggregate'}).hf_cache_hit)
                self.assertEqual(provider.provider_post('https://fixture.invalid/models/fake', json={'contents': [{'inline_data': {'data': 'synthetic'}}]}).status_code, 403)
                privacy.change_cloud_consent(self.user['id'], False, privacy.PRIVACY_NOTICE_VERSION)
                self.assertEqual(provider.provider_post('https://fixture.invalid/models/fake', json={'state': 'aggregate'}).status_code, 403)
                self.assertEqual(post.call_count, 1)
        finally:
            provider.REQUEST_USER_ID.reset(token)

    def test_export_is_owned_uncached_and_excludes_authentication_hashes(self):
        own = self.claim(self.user['id'])
        other = self.create('other_fixture'); other_id = self.claim(other['id'])
        response = self.client.get('/api/me/export')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['cache-control'], 'no-store')
        exported = response.json()
        self.assertEqual([row['id'] for row in exported['claims']], [own])
        self.assertNotIn(other_id, [row['id'] for row in exported['claims']])
        for field in ('password_hash', 'session_token', 'token_hash', 'user_agent_hash'):
            self.assertNotIn('"' + field + '"', json.dumps(exported))
        self.assertIn('dataset units', exported['stored_money_units'])

    def test_profile_correction_and_cloud_toggle_are_scoped(self):
        other = self.create('other_fixture')
        self.assertEqual(self.client.patch('/api/me', json={'full_name': 'Corrected Synthetic', 'email': 'corrected@example.invalid'}).status_code, 200)
        self.assertEqual(self.client.get('/api/auth/me').json()['user']['full_name'], 'Corrected Synthetic')
        self.assertEqual(self.client.patch('/api/me', json={'full_name': 'Synthetic', 'email': other['email']}).status_code, 422)
        choice = self.client.put('/api/me/consents/cloud', json={'granted': True, 'notice_version': privacy.PRIVACY_NOTICE_VERSION})
        self.assertEqual(choice.status_code, 200)
        self.assertTrue(privacy.has_cloud_consent(self.user['id']))
        self.assertFalse(privacy.has_cloud_consent(other['id']))

    def test_erasure_checks_password_removes_owned_rows_and_preserves_benchmarks(self):
        own = self.claim(self.user['id']); benchmark = self.claim(self.user['id'], mock=1)
        other = self.create('other_fixture'); other_claim = self.claim(other['id'])
        db.save_evaluation(own, 'FixtureModel', .4, 0, .5, 1)
        with closing(db.get_connection()) as conn, conn:
            case_ids = []
            for reference, claim_id, owner in [('OWN-SYNTHETIC', own, self.user['id']), ('OTHER-SYNTHETIC', other_claim, other['id'])]:
                now = privacy.utc_now()
                identifier = conn.execute('''INSERT INTO review_cases(case_reference,claim_id,claim_snapshot_json,
                    created_by,assignee_id,status,route,priority,sla_due_at,created_at,updated_at)
                    VALUES (?,?,?,?,?,'OPEN','MANUAL_REVIEW','MEDIUM',?,?,?)''',
                    (reference, claim_id, '{}', owner, self.user['id'], now, now, now)).lastrowid
                case_ids.append(identifier)
                conn.execute("INSERT INTO case_events(case_id,actor_id,event_type,note,created_at) VALUES (?,?,'NOTE','Synthetic note',?)",
                             (identifier, self.user['id'], now))
        self.assertEqual(self.client.request('DELETE', '/api/me', json={'password': 'wrong'}).status_code, 403)
        response = self.client.request('DELETE', '/api/me', json={'password': self.password})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['erasure_receipt']), 32)
        with closing(db.get_connection()) as conn:
            self.assertIsNone(conn.execute('SELECT id FROM users WHERE id=?', (self.user['id'],)).fetchone())
            self.assertIsNone(conn.execute('SELECT id FROM claims WHERE id=?', (own,)).fetchone())
            self.assertIsNotNone(conn.execute('SELECT id FROM claims WHERE id=?', (other_claim,)).fetchone())
            self.assertIsNone(conn.execute('SELECT user_id FROM claims WHERE id=?', (benchmark,)).fetchone()[0])
            for table in ('consent_records', 'user_sessions', 'security_events'):
                self.assertEqual(conn.execute('SELECT count(*) FROM ' + table + ' WHERE user_id=?', (self.user['id'],)).fetchone()[0], 0)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            self.assertIsNone(conn.execute('SELECT id FROM review_cases WHERE id=?', (case_ids[0],)).fetchone())
            self.assertIsNone(conn.execute('SELECT assignee_id FROM review_cases WHERE id=?', (case_ids[1],)).fetchone()[0])
            self.assertEqual(conn.execute('SELECT count(*) FROM case_events WHERE actor_id=?', (self.user['id'],)).fetchone()[0], 0)
        self.assertEqual(self.client.get('/api/me/export').status_code, 401)

    def test_retention_cleans_old_owned_records_but_keeps_one_year_security_and_benchmarks(self):
        old = self.create('inactive_fixture'); old_claim = self.claim(old['id']); benchmark = self.claim(old['id'], mock=2)
        own = self.claim(self.user['id'])
        now = datetime.now(timezone.utc)
        ancient = (now - timedelta(days=privacy.DATA_RETENTION_DAYS + 2)).isoformat()
        with closing(db.get_connection()) as conn, conn:
            conn.execute('UPDATE users SET created_at=? WHERE id=?', (ancient, old['id']))
            conn.execute('UPDATE claims SET created_at=? WHERE id=?', (ancient, own))
            conn.execute("INSERT INTO security_events(user_id,event,created_at_utc) VALUES (NULL,'login_failed',?)", ((now - timedelta(days=364)).isoformat(),))
            conn.execute("INSERT INTO security_events(user_id,event,created_at_utc) VALUES (NULL,'login_failed',?)", ((now - timedelta(days=366)).isoformat(),))
        self.assertTrue(privacy.run_retention(now=now, force=True)['ran'])
        self.assertFalse(privacy.run_retention(now=now)['ran'])
        with closing(db.get_connection()) as conn:
            self.assertIsNone(conn.execute('SELECT id FROM users WHERE id=?', (old['id'],)).fetchone())
            self.assertIsNone(conn.execute('SELECT id FROM claims WHERE id=?', (old_claim,)).fetchone())
            self.assertIsNotNone(conn.execute('SELECT id FROM claims WHERE id=?', (benchmark,)).fetchone())
            self.assertIsNone(conn.execute('SELECT id FROM claims WHERE id=?', (own,)).fetchone())
            self.assertEqual(conn.execute("SELECT count(*) FROM security_events WHERE event='login_failed'").fetchone()[0], 1)


if __name__ == '__main__': unittest.main()
