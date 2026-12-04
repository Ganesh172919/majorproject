"""Startup readiness and score-preserving, one-transform comparison APIs."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ml-service'))
from fastapi.testclient import TestClient
from app.main import app
from app.services.classical_service import _load_preprocessor

CLAIM = dict(ClaimAmount=1250., ClaimDate='2024-03-15', PatientAge=45, PatientGender='F',
             ProviderSpecialty='Cardiology', PatientIncome=65000., PatientMaritalStatus='Married',
             PatientEmploymentStatus='Employed', ClaimType='Routine', ClaimSubmissionMethod='Online', Cluster=0)


class ModelStartupComparison(unittest.TestCase):
    def test_readiness_and_comparisons_preserve_all_eleven_scores(self):
        app.state.models_ready = False
        self.assertEqual(TestClient(app).get('/health/ready').status_code, 503)
        with TestClient(app) as client:
            self.assertEqual(client.get('/health').status_code, 200)
            self.assertEqual(client.get('/health/ready').json()['models_loaded'], 11)
            prep = _load_preprocessor()
            for family, count in [('ml', 6), ('dl', 5)]:
                with patch.object(prep, 'transform', wraps=prep.transform) as transform:
                    response = client.post(f'/predict/{family}/compare', json=CLAIM)
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertEqual(transform.call_count, 1)
                results = response.json()['results']
                self.assertEqual(len(results), count)
                self.assertGreaterEqual(response.json()['total_latency_ms'], 0)
                for result in results:
                    single = client.post(f'/predict/{family}', params={'model': result['model_name']}, json=CLAIM)
                    self.assertEqual(single.status_code, 200)
                    self.assertAlmostEqual(single.json()['fraud_score'], result['fraud_score'], delta=1e-9)
                    self.assertEqual(result['feature_count'], 29)
                    self.assertFalse(result['score_is_calibrated'])
        self.assertEqual(TestClient(app).get('/health/ready').status_code, 503)

    def test_failed_warmup_never_reports_ready(self):
        with patch('app.main.warm_models', side_effect=FileNotFoundError('Fixture: unavailable artifact')):
            with TestClient(app) as client:
                self.assertEqual(client.get('/health/ready').status_code, 503)


if __name__ == '__main__':
    unittest.main(verbosity=2)
