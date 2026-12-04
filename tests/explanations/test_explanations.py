"""Independent study-policy boundary controls, free-only requests and public catalogue projection."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Approch-1'))
from src import decision_model as decisions, structured_decisions as wire, free_decision_catalogue as catalogue
from src.auth_and_chat import ModelChatRequest

CLAIM = {'ClaimAmount': 380., 'PatientIncome': 75000., 'PatientAge': 45, 'ClaimType': 'Routine', 'Cluster': 0}


class ExplanationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.engine = decisions.ClaimDecisionModel()
        self.engine.openrouter_keys = []

    def run_policy(self, changes=None, scores=(.1, .2)):
        predictions = {str(i): {'probability': score} for i, score in enumerate(scores)}
        result = self.engine.evaluate_claim({**CLAIM, **(changes or {})}, predictions, force_heuristic=True)
        trace = result['decision_trace']
        self.assertEqual(trace['final_verdict'], result['verdict'])
        self.assertEqual(trace['local_verdict'], result['verdict'])
        self.assertEqual(trace['policy'], result['policy_trace'])
        self.assertTrue(trace['requires_human_review'])
        self.assertIsNone(trace['typed_signal'])
        return result

    def test_mean_routing_boundaries(self):
        for score, route, flags in [(.44999, 'APPROVED', 0), (.45, 'FLAGGED_FOR_INVESTIGATION', 0),
                                    (.69999, 'FLAGGED_FOR_INVESTIGATION', 0), (.70, 'FLAGGED_FOR_INVESTIGATION', 1),
                                    (.79999, 'FLAGGED_FOR_INVESTIGATION', 1), (.80, 'ESCALATED_TO_SIU', 1)]:
            with self.subTest(score=score):
                result = self.run_policy(scores=(score,))
                self.assertEqual(result['verdict'], route)
                self.assertEqual(result['policy_trace']['flag_count'], flags)

    def test_all_six_condition_boundaries_and_exact_flag_lineage(self):
        cases = [({'Cluster': 1}, {'HISTORICAL_CLUSTER'}), ({'ClaimAmount': 15000}, set()),
                 ({'ClaimAmount': 15000.01}, {'AMOUNT_MODEL_UNITS'}),
                 ({'ClaimAmount': 6000, 'PatientIncome': 15000}, set()),
                 ({'ClaimAmount': 6000.01, 'PatientIncome': 15000}, {'AMOUNT_INCOME_RATIO'}),
                 ({'ClaimType': 'Emergency', 'ClaimAmount': 199.99}, {'EMERGENCY_AMOUNT'}),
                 ({'ClaimType': 'Emergency', 'ClaimAmount': 200}, set()),
                 ({'PatientAge': 80, 'ClaimAmount': 8001}, set()),
                 ({'PatientAge': 81, 'ClaimAmount': 8000}, set()),
                 ({'PatientAge': 81, 'ClaimAmount': 8000.01}, {'AGE_ROUTINE_AMOUNT'}),
                 ({'PatientIncome': 0}, set())]
        for change, expected in cases:
            with self.subTest(change=change):
                result = self.run_policy(change)
                rows = result['policy_trace']['conditions']
                self.assertEqual({r['id'] for r in rows if r['triggered']}, expected)
                self.assertEqual([r['explanation'] for r in rows if r['triggered']], result['flagged_indicators'])

    def test_three_flags_escalate_without_a_high_model_mean(self):
        result = self.run_policy({'Cluster': 1, 'ClaimAmount': 16000, 'PatientIncome': 20000})
        self.assertEqual(result['verdict'], 'ESCALATED_TO_SIU')
        self.assertEqual(result['policy_trace']['flag_count'], 3)

    def test_missing_invalid_predictions_cannot_become_routine(self):
        result = self.run_policy(scores=(None, True, float('nan'), -1, 1.1, '0.1'))
        self.assertEqual(result['verdict'], 'FLAGGED_FOR_INVESTIGATION')
        self.assertEqual(result['policy_trace']['valid_model_count'], 0)
        self.assertTrue(result['policy_trace']['missing_model_evidence'])

    def test_typed_signal_is_question_specific_and_never_downgrades(self):
        self.engine.openrouter_keys = ['test-only-placeholder']
        for focus, probability, score, expected in [('screening', .8, .1, 'FLAGGED_FOR_INVESTIGATION'),
                    ('screening', .799999, .1, 'APPROVED'), ('disagreement', .99, .1, 'APPROVED'),
                    ('missing_evidence', .99, .1, 'APPROVED'), ('screening', 0, .9, 'ESCALATED_TO_SIU')]:
            with self.subTest(focus=focus, probability=probability, score=score):
                attempt = {'key_index': 0, 'actual_model': wire.RESPAN_MODEL, 'status': 'valid'}
                with patch.object(decisions, 'cloud_allowed', return_value=True), patch.object(decisions, 'cooldown_remaining', return_value=0), \
                     patch.object(decisions, 'request_decision', return_value=(probability, [attempt])):
                    result = self.engine.evaluate_claim(CLAIM, {'m': {'probability': score}},
                        preferred_provider='openrouter', model_override=wire.RESPAN_MODEL, decision_focus=focus)
                self.assertEqual(result['verdict'], expected)
                self.assertEqual(result['decision_trace']['typed_signal']['can_add_referral'], focus == 'screening')

    def test_chat_free_model_options_are_strict(self):
        value = ModelChatRequest.model_validate({'message': 'Explain the attached claim',
            'decision_options': {'provider': 'openrouter', 'model': wire.RESPAN_MODEL}})
        self.assertEqual(value.decision_options.model, wire.RESPAN_MODEL)
        for change in [{'model': 'paid/model'}, {'allow_backup': 'true'}, {'provider': 'unknown'}, {'api_key': 'do-not-accept'}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                ModelChatRequest.model_validate({'message': 'x', 'decision_options': change})

    def test_absent_cloud_consent_prevents_remote_decision_requests(self):
        self.engine.openrouter_keys = ['test-only-placeholder']
        with patch.object(decisions, 'cloud_allowed', return_value=False), patch.object(decisions, 'request_decision') as remote:
            result = self.engine.evaluate_claim(CLAIM, {'m': {'probability': .1}}, preferred_provider='openrouter')
        remote.assert_not_called(); self.assertEqual(result['decision_source'], 'local_policy')
        self.assertIn('consent', result['provider_fallback_reason'])


class FreeOnlyTests(unittest.TestCase):
    def response(self, cost=None):
        response = requests.Response(); response.status_code = 200
        body = {'model': wire.RESPAN_MODEL, 'answers': {'review_signal': {'type': 'noul', 'noul': .4}}}
        if cost is not None: body['usage'] = {'cost': cost}
        response._content = json.dumps(body).encode()
        return response

    def test_request_caps_every_supported_price_axis_at_zero(self):
        with patch.object(wire, 'provider_post', return_value=self.response(0)) as post:
            value, attempts = wire.request_decision('https://openrouter.ai/api/v1', ['fixture'], wire.RESPAN_MODEL,
                {'checkpoints_measured': 2}, 'screening', time.perf_counter() + 5, lambda _: 1)
        self.assertEqual(value, .4)
        self.assertEqual(post.call_args.kwargs['json']['provider']['max_price'], {'prompt': 0, 'completion': 0, 'request': 0, 'image': 0})
        self.assertTrue(attempts[0]['zero_price_ceiling'])

    def test_paid_ids_rejected_before_network_and_charged_replies_not_cached(self):
        with patch.object(wire, 'provider_post') as post, self.assertRaises(ValueError):
            wire.request_decision('https://openrouter.ai/api/v1', ['fixture'], 'parallel/decisions-fast', {}, 'screening', time.perf_counter()+5, lambda _:1)
        post.assert_not_called()
        with patch.object(wire, 'provider_post', return_value=self.response(.001)), patch.object(wire, 'accept_response') as cache:
            value, attempts = wire.request_decision('https://openrouter.ai/api/v1', ['fixture'], wire.RESPAN_MODEL, {}, 'screening', time.perf_counter()+5, lambda _:1)
        self.assertIsNone(value); cache.assert_not_called(); self.assertEqual(attempts[0]['status'], 'failed')

    def test_zero_token_price_does_not_hide_a_request_charge_or_unknown_price(self):
        self.assertTrue(catalogue.zero_priced({'prompt': '0', 'completion': '0', 'request': '0'}))
        for pricing in [{'prompt': '0', 'completion': '0', 'request': '.001'}, {'prompt': '0'},
                        {'prompt': False, 'completion': 0}, {'prompt': 'NaN', 'completion': '0'},
                        {'prompt': '-1', 'completion': '0'}, {'prompt': '0', 'completion': '0', 'other': 'unknown'}]:
            with self.subTest(pricing=pricing): self.assertFalse(catalogue.zero_priced(pricing))

    def test_public_projection_never_substitutes_a_paid_or_unknown_model(self):
        result = catalogue.project_catalogue({'data': [
            {'id': wire.RESPAN_MODEL, 'pricing': {'prompt':'0','completion':'0'}},
            {'id': 'parallel/decisions-fast', 'pricing': {'prompt':'0','completion':'0','request':'.001'}},
            {'id': 'unknown/free', 'pricing': {'prompt':'0','completion':'0'}}]})
        self.assertEqual(len(result['models']), 2)
        self.assertTrue(result['models'][0]['zero_priced'])
        self.assertEqual(result['models'][1]['status'], 'not_listed')

    def test_refresh_failure_retains_dated_snapshot_without_claiming_live_success(self):
        with patch.object(catalogue, '_cached', None), patch.object(catalogue.requests, 'Session', side_effect=requests.ConnectionError):
            result = catalogue.catalogue(refresh=True)
        self.assertEqual(result['observation'], 'historical_snapshot')
        self.assertFalse(result['inference_availability_verified']); self.assertFalse(result['paid_fallback_allowed'])
        self.assertIn('refresh_error', result)


if __name__ == '__main__': unittest.main()
