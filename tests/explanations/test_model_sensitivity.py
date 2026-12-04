"""Explanation provenance must follow the object whose score was measured."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from src.xai import explain_single_claim, _optional_tree_shap


class ModelIdentityTests(unittest.TestCase):
    def setUp(self):
        # Disposable deterministic control, never a project checkpoint.
        self.model = RandomForestClassifier(n_estimators=3, random_state=7).fit(
            [[0, 0], [0, 1], [1, 0], [1, 1]], [0, 0, 1, 1])
        self.x = np.array([1., 0.])
        self.names = ['ClaimAmount', 'PatientAge']

    def test_forest_identity_and_scores_are_bound_to_scored_forest(self):
        result = explain_single_claim(self.x, self.names, np.zeros(2), self.model)
        self.assertEqual(result['model_name'], 'RandomForestClassifier')
        self.assertEqual(result['score'], round(self.model.predict_proba([self.x])[0, 1], 6))

    def test_wrapper_identity_is_not_replaced_by_an_estimator_attribute(self):
        class ScoringWrapper:
            classes_ = np.array([0, 1])
            def __init__(self, estimator):
                self.estimator = estimator
            def predict_proba(self, values):
                return np.tile([.75, .25], (len(values), 1))
        result = explain_single_claim(self.x, self.names, np.zeros(2), ScoringWrapper(self.model))
        self.assertEqual(result['model_name'], 'ScoringWrapper')
        self.assertEqual(result['score'], .25)

    def test_optional_shap_receives_exact_scoring_object(self):
        received = []
        def tree_explainer(model):
            received.append(model)
            return lambda values: SimpleNamespace(values=np.zeros((1, 2, 2)))
        with patch.dict(sys.modules, {'shap': SimpleNamespace(TreeExplainer=tree_explainer)}):
            result = _optional_tree_shap(self.model, self.x, self.names)
        self.assertTrue(result['available'])
        self.assertIs(received[0], self.model)
        self.assertEqual(len(result['attributions']), 2)


if __name__ == '__main__':
    unittest.main()
