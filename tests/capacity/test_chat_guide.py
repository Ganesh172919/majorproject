"""Technical guide answers must address specific guard and weighting questions."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from src.auth_and_chat import _query_cloud_advisor


class ChatGuideTests(unittest.TestCase):
    def test_leakage_question_takes_precedence_over_generic_explanation(self):
        answer = _query_cloud_advisor(None, 'Explain why ClaimStatus was excluded to prevent target leakage.', {}, {}, {})
        self.assertIn('recorded after adjudication', answer)
        self.assertIn('PatientID', answer)
        self.assertIn('Cluster is synthetic', answer)
        self.assertNotIn('exact SHAP', answer)

    def test_weighting_explains_training_effect_without_accuracy_claim(self):
        answer = _query_cloud_advisor(None, 'How does scale_pos_weight=15.67 rebalance 6% prevalence?', {}, {}, {})
        self.assertIn('94/6 = 15.6667', answer)
        self.assertIn('gradients and Hessians', answer)
        self.assertIn('held-out evaluation', answer)


if __name__ == '__main__':
    unittest.main()
