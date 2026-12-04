"""Currency display and provider boundaries; no network or production writes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from src import claim_intelligence as intelligence
from src import decision_model
from src.india_billing import inr_bill
from src.money import CLAIM_PROVIDER_FIELDS, provider_claim, units_to_inr
from src.provider_runtime import LANGUAGE
from src.structured_decisions import decision_evidence
from pypdf import PdfReader


class INRBoundaryTests(unittest.TestCase):
    def test_concurrent_inr_variants_preserve_source_and_sum_to_total(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = folder / 'archived.pdf'
            source.write_bytes(b'archived-source-bytes-do-not-rewrite')
            digest = sha256(source.read_bytes()).hexdigest()
            claim = {'id': 12, 'claim_reference': 'BENCH-FIXTURE', 'claim_amount': 9997.2, 'claim_date': '2024-03-15'}
            with ThreadPoolExecutor(max_workers=4) as pool:
                outputs = list(pool.map(lambda _: inr_bill(claim, source, folder / 'inr'), range(4)))
            self.assertEqual(len({row[0]['inr_pdf_sha256'] for row in outputs}), 1)
            data, pdf = outputs[0]
            self.assertEqual(sha256(source.read_bytes()).hexdigest(), digest)
            self.assertAlmostEqual(sum(row['total'] for row in data['line_items']), data['total_billed'], places=2)
            pages = PdfReader(pdf).pages
            self.assertEqual(len(pages), 1)
            text = pages[0].extract_text()
            for expected in ('Billing currency: INR (₹)', 'ROHINI ID', 'Doctor registration no.', '8,29,767.60', 'not issuer authenticity'):
                self.assertIn(expected, text)
            self.assertNotIn('NPI', text)
            self.assertNotIn('USD', text)

    def test_claim_packet_explicit_allowlist(self):
        claim = {key: 1 for key in CLAIM_PROVIDER_FIELDS}
        claim.update(ClaimAmount=1000, PatientIncome=65000, patient_name='PRIVATE-SENTINEL',
                     ClaimID='PRIVATE-SENTINEL', state='PRIVATE-SENTINEL', pin_code='PRIVATE-SENTINEL')
        data = provider_claim(claim)
        self.assertEqual(set(data), {*CLAIM_PROVIDER_FIELDS, 'amount_currency', 'inr_per_model_unit'})
        self.assertEqual(data['ClaimAmount'], units_to_inr(1000))
        self.assertNotIn('PRIVATE-SENTINEL', json.dumps(data))

    def test_explanation_packet_has_fixed_keys_inr_and_language(self):
        claim = {'ClaimAmount': 1000, 'PatientIncome': 65000, 'PatientAge': 42, 'patient_name': 'PRIVATE-SENTINEL'}
        shap = {'fields': [{'field': 'ClaimAmount', 'label': 'untrusted', 'value': '1,000.00', 'direction': 'raises'},
                           {'field': 'patient_name', 'label': 'PRIVATE-SENTINEL', 'value': 'PRIVATE-SENTINEL', 'direction': 'raises'}]}
        token = LANGUAGE.set('kn-IN')
        try:
            data = intelligence.explanation_provider_facts(claim, {'route': 'MANUAL_REVIEW', 'priority': 'HIGH'}, .4,
                        400, 100, ['RC-01'], {'labels': ['Fraud']}, shap,
                        {'fired': [{'id': 'R01', 'severity': 'HIGH', 'detail': 'PRIVATE-SENTINEL'}]})
        finally:
            LANGUAGE.reset(token)
        self.assertEqual(set(data), {'route', 'priority', 'probability', 'expected_loss', 'review_cost', 'cost_scope',
            'reason_codes', 'conformal_labels', 'top_drivers', 'rules', 'amount_currency', 'inr_per_model_unit', 'response_language'})
        self.assertEqual(set(data['top_drivers'][0]), {'field', 'label', 'value', 'direction'})
        self.assertEqual(set(data['rules'][0]), {'id', 'severity'})
        self.assertEqual(data['expected_loss'], units_to_inr(400))
        self.assertEqual(data['top_drivers'][0]['value'], units_to_inr(1000))
        self.assertEqual(data['response_language'], 'kn-IN')
        self.assertNotIn('PRIVATE-SENTINEL', json.dumps(data))

    def test_aggregate_decision_and_agent_packets_do_not_copy_metadata(self):
        local = {'consensus_ml_risk': 50, 'flagged_indicators': ['test'], 'patient_name': 'PRIVATE-SENTINEL'}
        data = decision_evidence(local, {'fixture': {'probability': .5}}, {'rule_hits': 1, 'state': 'PRIVATE-SENTINEL'})
        self.assertEqual(set(data), {'context', 'checkpoints_measured', 'checkpoints_above_screening_cutoff',
                                    'mean_checkpoint_score', 'screening_rule_count', 'rule_hits'})
        model = decision_model.ClaimDecisionModel()
        observed = []
        with patch.object(model, '_run_agent_synthesis', side_effect=lambda packet: observed.append(packet) or {'decision_source': 'fixture'}):
            model.synthesize_investigation({'review_route': 'MANUAL_REVIEW', 'agentic_risk_pct': 50,
                'model_comparison': {'fraud_votes_count': 1, 'total_signals': 3, 'missing_signals': 0},
                'policy_rules': {'triggered_count': 1}, 'state': 'PRIVATE-SENTINEL'})
        self.assertEqual(set(observed[0]), {'review_route', 'agent_risk_pct', 'risk_votes', 'signals_measured', 'signals_missing', 'rule_hits'})
        self.assertNotIn('PRIVATE-SENTINEL', json.dumps(observed))


if __name__ == '__main__':
    unittest.main()
