"""Fault injection: corrupt evidence must never become a normal risk verdict."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ml-service'))
from fastapi.testclient import TestClient
from app.main import app
from app.services import classical_service as classical, dl_service as dl
from app.services.inference_integrity import InferenceIntegrityError

FEATURES = np.zeros((1, 29), dtype=np.float32)
CLAIM = dict(ClaimAmount=1250., ClaimDate='2024-03-15', PatientAge=45, PatientGender='F',
             ProviderSpecialty='Cardiology', PatientIncome=65000., PatientMaritalStatus='Married',
             PatientEmploymentStatus='Employed', ClaimType='Routine', ClaimSubmissionMethod='Online', Cluster=0)


class FixedNeural(torch.nn.Module):
    def __init__(self, value):
        super().__init__()
        self.value = torch.as_tensor(value, dtype=torch.float32)

    def forward(self, _):
        return self.value

    def reconstruction_error(self, _):
        return self.value


class InferenceIntegrityTests(unittest.TestCase):
    def test_invalid_probabilities_are_rejected(self):
        for value in ([[0, np.nan]], [[0, np.inf]], [[2, -1]], [[.2, 1.1]],
                      [[.2, .2]], [[.4, .6], [.4, .6]], [.4, .6], [['invalid', 'output']]):
            with self.subTest(output=value):
                model = SimpleNamespace(classes_=np.array([0, 1]), predict_proba=lambda _: value)
                with patch.object(classical, '_load_model', return_value=model):
                    with self.assertRaises(InferenceIntegrityError):
                        classical.predict_classical_features(FEATURES, 'RandomForest')

    def test_class_order_must_not_silently_invert_fraud_score(self):
        model = SimpleNamespace(classes_=np.array([1, 0]), predict_proba=lambda _: [[.1, .9]])
        with patch.object(classical, '_load_model', return_value=model):
            with self.assertRaises(InferenceIntegrityError):
                classical.predict_classical_features(FEATURES, 'RandomForest')

    def test_invalid_margin_is_rejected_before_sigmoid(self):
        for value in ([np.inf], [-np.inf], [np.nan], [1, 2]):
            model = SimpleNamespace(classes_=np.array([0, 1]), decision_function=lambda _: value)
            with patch.object(classical, '_load_model', return_value=model):
                with self.assertRaises(InferenceIntegrityError):
                    classical.predict_classical_features(FEATURES, 'SVM')

    def test_invalid_neural_logit_is_rejected_before_sigmoid(self):
        for value in (np.inf, -np.inf, np.nan, [1, 2]):
            with patch.object(dl, '_load_model', return_value=(FixedNeural(value), {})):
                with self.assertRaises(InferenceIntegrityError):
                    dl.predict_dl_features(FEATURES, 'MLP')

    def test_invalid_reconstruction_error_is_rejected(self):
        for value in (np.inf, np.nan, -.01, [1, 2]):
            model = FixedNeural(value)
            model.threshold = .1
            with patch.object(dl, '_load_model', return_value=(model, {})):
                with self.assertRaises(InferenceIntegrityError):
                    dl.predict_dl_features(FEATURES, 'Autoencoder')

    def test_absent_or_invalid_threshold_never_uses_default(self):
        for value in (None, 0, -.1, np.nan, np.inf):
            model = FixedNeural(.1)
            model.threshold = value
            with patch.object(dl, '_load_model', return_value=(model, {})):
                with self.assertRaises(InferenceIntegrityError):
                    dl.predict_dl_features(FEATURES, 'Autoencoder')

    def test_loader_requires_fitted_autoencoder_threshold(self):
        # Invoke the uncached loader; no real weights are written or replaced.
        for value in ({}, {'threshold': 0}, {'threshold': np.nan}):
            with patch.object(dl.torch, 'load', return_value=value):
                with self.assertRaises(InferenceIntegrityError):
                    dl._load_model.__wrapped__('Autoencoder')

    def test_threshold_ties_and_finite_extreme_logits_keep_existing_semantics(self):
        for name, model, expected in [('MLP', FixedNeural(0), .5), ('MLP', FixedNeural(1000), 1.),
                                      ('Autoencoder', FixedNeural(.125), .5)]:
            model.threshold = .125
            with patch.object(dl, '_load_model', return_value=(model, {})):
                result = dl.predict_dl_features(FEATURES, name)
                self.assertEqual(result.fraud_score, expected)
                self.assertEqual(result.prediction, 'Fraud')
                self.assertFalse(result.score_is_calibrated)

    def test_all_http_entry_points_fail_without_partial_scores_or_verdicts(self):
        # No startup: predictor faults are isolated from the real artifact warm-up.
        client = TestClient(app)
        cases = [('/predict/ml', 'predict_classical'), ('/predict/dl', 'predict_dl'),
                 ('/predict', 'predict_dl'), ('/predict/ml/compare', 'predict_classical_features'),
                 ('/predict/dl/compare', 'predict_dl_features')]
        for route, target in cases:
            with self.subTest(route=route):
                with patch('app.api.predictions.' + target, side_effect=InferenceIntegrityError('private internal detail')):
                    response = client.post(route, json=CLAIM)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(set(response.json()), {'detail'})
                self.assertNotIn('private internal detail', response.text)
                self.assertNotIn('fraud_score', response.text)
                self.assertNotIn('prediction', response.text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
