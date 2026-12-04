"""Exercise the typed Decisions contract and separate Agent K fallback."""
import json
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.decision_model import ClaimDecisionModel
from src.structured_decisions import DECISION_MODELS

RESPAN, PARALLEL = DECISION_MODELS
CLAIM = {"ClaimAmount": 380, "PatientIncome": 62000, "PatientAge": 8, "ClaimType": "Routine", "Cluster": 0}
SCORES = {"xgboost": {"probability": 0.02}, "forest": {"probability": 0.06}}
INVESTIGATION = {
    "review_route": "MANUAL_REVIEW", "agentic_risk_pct": 18.0,
    "model_comparison": {"fraud_votes_count": 1, "total_signals": 6, "missing_signals": []},
    "policy_rules": {"triggered_count": 1}, "review_reason": "Screening signals disagree.",
}


def reply(model, probability, *, actual=None):
    return Mock(status_code=200, json=lambda: {
        "model": actual or model,
        "answers": {"review_signal": {"type": "noul", "noul": probability}},
    })


def error(status, retry=None):
    return Mock(status_code=status, headers={"Retry-After": retry} if retry else {})


class DecisionsTests(unittest.TestCase):
    def setUp(self):
        # The production runtime now requires consent and shared cooldown state.
        # These provider-schema tests use explicit mocked consent and isolated
        # cooldowns; the privacy/cache suites test the real controls separately.
        cooldowns = {}
        remaining = lambda key: max(0, cooldowns.get(key, 0) - time.monotonic())
        def cool(key, seconds, _reason): cooldowns[key] = time.monotonic() + seconds
        fixtures = [patch('src.decision_model.cloud_allowed', return_value=True),
                    patch('src.provider_runtime.cloud_allowed', return_value=True),
                    patch('src.decision_model.cooldown_remaining', side_effect=remaining),
                    patch('src.provider_runtime.cooldown_remaining', side_effect=remaining),
                    patch('src.provider_runtime.set_cooldown', side_effect=cool),
                    patch('src.provider_runtime.cached_response', return_value=None),
                    patch('src.provider_runtime.cache_response')]
        for fixture in fixtures:
            fixture.start(); self.addCleanup(fixture.stop)
        self.engine = ClaimDecisionModel()
        self.engine.openrouter_keys = ["fixture-1", "fixture-2"]
        self.engine.gemini_keys = []
        self.engine.groq_keys = []

    def call(self, model=None, **kwargs):
        return self.engine.evaluate_claim(CLAIM, SCORES, preferred_provider="openrouter", model_override=model, **kwargs)

    @patch("src.structured_decisions.requests.post")
    def test_exact_models_use_typed_decisions_endpoint(self, post):
        for model in DECISION_MODELS:
            with self.subTest(model=model):
                post.return_value = reply(model, .23, actual=model.removesuffix(":free") + "-20261106")
                result = self.call(model)
                url = post.call_args.args[0]
                sent = post.call_args.kwargs["json"]
                self.assertTrue(url.endswith("/api/alpha/decisions"))
                self.assertEqual(sent["model"], model)
                self.assertEqual(sent["questions"]["review_signal"]["type"], "noul")
                self.assertNotIn("messages", sent)
                state = json.loads(sent["state"]) if model == RESPAN else sent["state"]
                self.assertEqual(state["checkpoints_measured"], 2)
                self.assertEqual(result["decision_source"], "live_decisions")
                self.assertEqual(result["decision_probability"], .23)

    @patch("src.structured_decisions.requests.post")
    def test_automatic_fails_over_and_pinned_does_not(self, post):
        post.side_effect = [error(429, "45"), reply(PARALLEL, .51)]
        result = self.call()
        self.assertEqual([a["requested_model"] for a in result["provider_attempts"]], [RESPAN, PARALLEL])
        self.assertEqual(result["provider_attempts"][0]["retry_after_seconds"], 45)
        self.assertEqual(result["decision_source"], "live_decisions")
        result = self.call(RESPAN)
        self.assertEqual(result["decision_source"], "local_policy")
        self.assertEqual(result["provider_attempts"][0]["status"], "skipped")
        self.assertEqual(post.call_count, 2)

    @patch("src.structured_decisions.requests.post")
    def test_pinned_model_can_use_approved_backup(self, post):
        post.side_effect = [error(503), reply(RESPAN, .34)]
        result = self.call(PARALLEL, allow_backup=True)
        self.assertEqual([a["requested_model"] for a in result["provider_attempts"]], [PARALLEL, RESPAN])
        self.assertEqual(result["backup_model_requested"], RESPAN)
        self.assertEqual(result["model_used"], RESPAN)
        self.assertEqual(result["decision_source"], "live_decisions")

    @patch("src.structured_decisions.requests.post")
    def test_two_unavailable_models_still_return_local_rules(self, post):
        post.side_effect = [error(503), error(429)]
        result = self.call(RESPAN, allow_backup=True)
        self.assertEqual(result["decision_source"], "local_policy")
        self.assertEqual(result["verdict"], "APPROVED")
        self.assertEqual([a["http_status"] for a in result["provider_attempts"]], [503, 429])

    @patch("src.structured_decisions.requests.post")
    def test_rotates_rejected_key_and_reuses_working_key(self, post):
        post.side_effect = [error(403), reply(RESPAN, 0), reply(RESPAN, .1)]
        self.assertEqual(self.call(RESPAN)["decision_probability"], 0)
        self.call(RESPAN)
        self.assertEqual([r.kwargs["headers"]["Authorization"] for r in post.call_args_list],
                         ["Bearer fixture-1", "Bearer fixture-2", "Bearer fixture-2"])

    @patch("src.structured_decisions.requests.post")
    def test_malformed_or_refused_answers_fall_back(self, post):
        for value in (True, -0.1, 1.1, None, "0.5", float("nan"), float("inf")):
            with self.subTest(value=value):
                post.return_value = reply(RESPAN, value)
                self.assertEqual(self.call(RESPAN)["decision_source"], "local_policy")
        post.return_value = reply(RESPAN, .5, actual=PARALLEL)
        self.assertEqual(self.call(RESPAN)["decision_source"], "local_policy")

    @patch("src.structured_decisions.requests.post")
    def test_no_key_and_invalid_model_never_call_remote(self, post):
        self.engine.openrouter_keys = []
        self.assertIn("no configured", self.call()["provider_fallback_reason"])
        self.engine.openrouter_keys = ["fixture"]
        for invalid in ("openrouter/free", "respan/span-01-lite", "groq/model", "openai/gpt-5"):
            self.assertEqual(self.call(invalid)["decision_source"], "local_policy")
        post.assert_not_called()

    @patch("src.structured_decisions.requests.post")
    def test_explicit_local_never_calls_remote(self, post):
        result = self.engine.evaluate_claim(CLAIM, SCORES, preferred_provider="heuristic")
        self.assertEqual(result["requested_provider"], "heuristic")
        self.assertEqual(result["verdict"], "APPROVED")
        post.assert_not_called()

    @patch("src.structured_decisions.requests.post")
    def test_only_aggregate_evidence_leaves_the_app(self, post):
        post.return_value = reply(PARALLEL, .5)
        claim = {**CLAIM, "PatientID": "private-id", "ClaimStatus": "denied", "ClaimDate": "2024-10-12"}
        self.engine.evaluate_claim(
            claim, SCORES, {"top_risk_factors": ["private xai text"]}, preferred_provider="openrouter",
            model_override=PARALLEL, reviewer_note="reviewer private note",
            extra_evidence={"agentic_risk_pct": 13.17, "rule_hits": 1, "raw": "private text"},
        )
        state = post.call_args.kwargs["json"]["state"]
        self.assertEqual(state["agentic_risk_pct"], 13.2)
        self.assertEqual(state["checkpoints_measured"], 2)
        self.assertFalse(any(key in state for key in ("PatientID", "ClaimStatus", "ClaimDate", "raw", "ClaimAmount")))
        self.assertNotIn("private", json.dumps(state))

    @patch("src.structured_decisions.requests.post")
    def test_review_signal_can_only_add_a_manual_referral(self, post):
        post.return_value = reply(PARALLEL, .80)
        routine = self.call(PARALLEL)
        self.assertEqual(routine["verdict"], "FLAGGED_FOR_INVESTIGATION")
        self.assertEqual(routine["local_verdict"], "APPROVED")
        self.assertEqual(self.call(PARALLEL, decision_focus="disagreement")["verdict"], "APPROVED")
        self.assertIn("disagree", post.call_args.kwargs["json"]["questions"]["review_signal"]["instructions"])
        post.return_value = reply(PARALLEL, .01)
        escalated = self.engine.evaluate_claim({**CLAIM, "Cluster": 1, "ClaimAmount": 38000},
                                               SCORES, preferred_provider="openrouter", model_override=PARALLEL)
        self.assertEqual(escalated["verdict"], "ESCALATED_TO_SIU")
        self.assertTrue(escalated["requires_human_review"])

    @patch("src.structured_decisions.requests.post")
    def test_timeout_is_bounded_and_redacted(self, post):
        post.side_effect = requests.Timeout("private provider text")
        result = self.call(PARALLEL)
        self.assertEqual(result["decision_source"], "local_policy")
        self.assertNotIn("private", json.dumps(result))
        self.assertLessEqual(post.call_args.kwargs["timeout"], 4.5)
        self.assertFalse(post.call_args.kwargs["allow_redirects"])

    @patch("src.decision_model.requests.post")
    def test_agent_gemini_and_groq_fallback_keep_route(self, post):
        self.engine.gemini_keys = ["fixture-gemini"]
        self.engine.groq_keys = ["fixture-groq"]
        summary = {"evidence_summary": "A reviewer should compare the signals.",
                   "uncertainties": ["Evidence differs."], "review_actions": ["Check the source record."]}
        post.side_effect = [error(503), Mock(status_code=200, json=lambda: {
            "model": "fixture-groq", "choices": [{"message": {"content": json.dumps(summary)}}],
        })]
        result = self.engine.synthesize_investigation(INVESTIGATION)
        self.assertEqual(result["review_route"], "MANUAL_REVIEW")
        self.assertEqual(result["provider"], "groq")
        self.assertTrue(post.call_args_list[0].args[0].endswith("gemini-3.5-flash-lite:generateContent"))
        self.assertTrue(post.call_args_list[1].args[0].endswith("/chat/completions"))

    def test_agent_local_fallback_preserves_reason(self):
        result = self.engine.synthesize_investigation(INVESTIGATION)
        self.assertEqual(result["decision_source"], "local_policy")
        self.assertEqual(result["evidence_summary"], INVESTIGATION["review_reason"])
        self.assertEqual(result["review_route"], INVESTIGATION["review_route"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DecisionsTests)
    run = unittest.TextTestRunner(verbosity=2).run(suite)
    target = ROOT / "evaluation" / "decision_provider_validation.json"
    previous = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
              "offline_tests": {"run": run.testsRun, "failures": len(run.failures), "errors": len(run.errors),
                                "passed": run.wasSuccessful(), "uses_mocked_provider_responses": True},
              "models": list(DECISION_MODELS),
              "archived_chat_provider_checks": previous.get("archived_chat_provider_checks", previous.get("offline_tests"))}
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    raise SystemExit(not run.wasSuccessful())
