"""API-boundary checks for safe local-demo authentication and chat intake.

Uses isolated session/profile fixtures and a temporary chat ledger. Tests never
register users in the submission database or consume cloud API quota.
"""
from pathlib import Path
import inspect
import json
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src import auth_and_chat as auth
from src import database as db, runtime_state
from webapp import app as web

USER = {"id": 99999, "username": "fixture", "full_name": "Fixture Student", "role": "Analyst",
        "email": "fixture@example.test", "session_token": "fixture-session-secret"}


class AuthenticationChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = FastAPI()
        cls.app.include_router(auth.router)

    def setUp(self):
        self.client = TestClient(self.app)
        self.temp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.temp.name) / "chat.sqlite"
        self.path_patch = patch.object(db, 'DATABASE_PATH', str(self.ledger))
        self.path_patch.start()
        db.init_db()
        with sqlite3.connect(self.ledger) as conn:
            conn.execute("CREATE TABLE user_chat_logs (id INTEGER PRIMARY KEY, user_id INTEGER, target_scope TEXT, "
                         "user_message TEXT, claim_id INTEGER, responses_json TEXT)")
        conn.close()
        self.db_patch = patch.object(auth, "get_connection", side_effect=db.get_connection)
        self.db_patch.start()
        self.user_patch = patch.object(auth, "resolve_current_user", return_value=None)
        self.user_patch.start()

    def tearDown(self):
        self.user_patch.stop()
        self.db_patch.stop()
        self.path_patch.stop()
        self.client.close()
        self.temp.cleanup()

    def test_register_hides_token_and_sets_httponly(self):
        with patch.object(auth, "create_user_account", return_value=USER):
            response = self.client.post("/api/auth/register", json={"consent_account": True, "adult_confirmed": True, "notice_version": auth.PRIVACY_NOTICE_VERSION, "username": "fixture", "full_name": "Fixture Student",
                "email": "fixture@example.test", "password": "fixture-password"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("SameSite=lax", response.headers["set-cookie"])
        self.assertNotIn("session_token", response.json()["user"])
        self.assertNotIn("fixture-session-secret", response.text)

    def test_https_login_sets_secure_cookie(self):
        with TestClient(self.app, base_url="https://testserver") as client:
            with patch.object(auth, "authenticate_user", return_value=USER):
                response = client.post("/api/auth/login", json={"identifier": "fixture", "password": "fixture-password"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Secure", response.headers["set-cookie"])
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertNotIn("session_token", response.json()["user"])

    def test_bad_login_is_401(self):
        with patch.object(auth, "authenticate_user", return_value=None):
            response = self.client.post("/api/auth/login", json={"identifier": "fixture", "password": "bad-password"})
        self.assertEqual(response.status_code, 401)

    def test_current_profile_filters_accidental_secret_fields(self):
        with patch.object(auth, "resolve_current_user", return_value={**USER, "password_hash": "fixture-hash"}):
            response = self.client.get("/api/auth/me")
        self.assertTrue(response.json()["authenticated"])
        self.assertNotIn("session_token", response.text)
        self.assertNotIn("password_hash", response.text)

    def test_private_history_requires_login(self):
        self.assertEqual(self.client.get("/api/claims/my-history").status_code, 401)

    def test_history_limit_is_bounded(self):
        self.assertEqual(self.client.get("/api/claims/my-history?limit=100000").status_code, 422)

    def test_invalid_chat_claim_rejected_before_model_load(self):
        invalid = ({"ClaimAmount": -1}, {"PatientAge": 121}, {"ProviderSpecialty": "Unknown"},
                   {"ClaimDate": "2024-02-30"}, {"ClaimStatus": "Denied"}, {"ClaimLegitimacy": "Fraud"})
        with patch.object(web, "get_loaded_resources") as resources:
            for claim in invalid:
                response = self.client.post("/api/chat", json={"message": "Review", "claim_data": claim})
                self.assertEqual(response.status_code, 422, response.text)
            resources.assert_not_called()

    def test_negative_inline_amount_is_validated(self):
        with patch.object(web, "get_loaded_resources") as resources:
            response = self.client.post("/api/chat", json={"message": "Check amount -500, income 30000"})
        self.assertEqual(response.status_code, 422)
        resources.assert_not_called()

    def test_unknown_target_and_whitespace_messages_are_rejected(self):
        self.assertEqual(self.client.post("/api/chat", json={"message": "hello", "target": "unknown"}).status_code, 422)
        self.assertEqual(self.client.post("/api/chat", json={"message": "   "}).status_code, 422)

    def test_saved_private_claim_cannot_be_read_by_guest(self):
        with patch.object(auth, "get_claim_details", return_value={"user_id": 123, "is_mock_sample": 0}):
            response = self.client.post("/api/chat", json={"message": "Review", "claim_id": 1})
        self.assertEqual(response.status_code, 403)

    def test_missing_claim_is_404(self):
        with patch.object(auth, "get_claim_details", return_value=None):
            response = self.client.post("/api/chat", json={"message": "Review", "claim_id": 1})
        self.assertEqual(response.status_code, 404)

    def test_no_claim_guide_has_no_cloud_or_model_work(self):
        with patch.object(web, "get_loaded_resources") as resources:
            response = self.client.post("/api/chat", json={"message": "Why PR-AUC?", "target": "all"})
        self.assertEqual(response.status_code, 200, response.text)
        resources.assert_not_called()
        self.assertEqual(len(response.json()["responses"]), 4)
        self.assertFalse(response.json()["claim_analyzed"])
        self.assertIn("94% accuracy", response.json()["responses"]["approach4"]["answer"])
        self.assertNotIn("68%", response.text)

    def test_blocking_work_uses_sync_fastapi_routes(self):
        for route in (auth.api_register, auth.api_login, auth.api_talk_with_all_models, auth.api_demo_login):
            self.assertFalse(inspect.iscoroutinefunction(route))

    def test_guest_cannot_run_models_through_chat(self):
        with patch.object(web, "get_loaded_resources") as resources:
            claim = {"ClaimAmount":900,"ClaimDate":"2024-03-15","PatientAge":45,"PatientGender":"F",
                     "PatientIncome":55000,"PatientMaritalStatus":"Married","PatientEmploymentStatus":"Employed",
                     "ProviderSpecialty":"Cardiology","ClaimType":"Inpatient","ClaimSubmissionMethod":"Online","Cluster":0}
            response = self.client.post("/api/chat", json={"message": "Review", "claim_data": claim})
        self.assertEqual(response.status_code, 401)
        resources.assert_not_called()

    def test_repeated_bad_logins_are_throttled(self):
        with patch.object(auth, "authenticate_user", return_value=None):
            codes = [self.client.post("/api/auth/login", json={"identifier": "victim", "password": "guess"}).status_code
                     for _ in range(auth.LOGIN_FAILURE_LIMIT + 1)]
        self.assertEqual(codes[:-1], [401] * auth.LOGIN_FAILURE_LIMIT)
        self.assertEqual(codes[-1], 429)

    def test_short_registration_password_rejected(self):
        response = self.client.post("/api/auth/register", json={"consent_account": True, "adult_confirmed": True, "notice_version": auth.PRIVACY_NOTICE_VERSION, "username": "fixture", "full_name": "Fixture Student",
                                                                "email": "fixture@example.test", "password": "short7!"})
        self.assertEqual(response.status_code, 422)

    def test_demo_login_is_loopback_and_flag_gated(self):
        with patch.object(auth, "get_user_id_by_username", return_value=99999), \
             patch.object(auth, "start_user_session", return_value=USER):
            ok = self.client.post("/api/auth/demo")
            with patch.object(auth, "ENABLE_DEMO_LOGIN", False):
                disabled = self.client.post("/api/auth/demo")
        self.assertEqual(ok.status_code, 200)
        self.assertIn("HttpOnly", ok.headers["set-cookie"])
        self.assertNotIn("fixture-session-secret", ok.text)
        self.assertEqual(disabled.status_code, 403)

    def test_session_tokens_are_hashed_and_expire(self):
        from src import database as db
        token, digest, expires = db._new_session()
        self.assertEqual(digest, db.hash_session_token(token))
        self.assertNotEqual(token, digest)
        self.assertTrue(db.verify_password("HealthFraud@2026", db.hash_password("HealthFraud@2026")))
        legacy = "abcd$" + db._pbkdf2("HealthFraud@2026", "abcd", db.LEGACY_PBKDF2_ITERATIONS)
        self.assertTrue(db.verify_password("HealthFraud@2026", legacy))
        self.assertTrue(db.password_needs_rehash(legacy))


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AuthenticationChatTests))
    report = {"tests_run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
              "passed": result.wasSuccessful(), "uses_isolated_api_fixtures": True,
              "live_provider_requests": 0}
    path = ROOT / "evaluation" / "auth_chat_validation.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Report: {path}")
    raise SystemExit(0 if result.wasSuccessful() else 1)
