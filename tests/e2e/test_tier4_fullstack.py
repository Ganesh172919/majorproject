"""
Tier 4: Clinical Billing Scenarios E2E Test Suite.
Real-world clinical fraud patterns and legitimate controls evaluated end-to-end (8 tests).
"""
import json
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

# Setup path roots
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPROACH1_ROOT = PROJECT_ROOT / "Approch-1"
APPROACH2_ROOT = PROJECT_ROOT / "Approch-2-DL"
SUBMISSION_ROOT = PROJECT_ROOT / "submission"

for p in [str(PROJECT_ROOT), str(APPROACH1_ROOT), str(SUBMISSION_ROOT / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)


class TestTier4Fullstack(unittest.TestCase):
    """Tier 4: Clinical fraud archetypes and legitimate clinical controls."""

    def test_t4_01_pediatric_adult_mismatch_phantom(self):
        """TC-T4-CLIN-01: Pediatric Adult Demographic Specialty Mismatch (Phantom Invoicing)."""
        from src.agentic_engine import run_deterministic_fraud_rules
        from src.decision_model import ClaimDecisionModel

        # 54-year-old adult male billed by a Pediatric specialist
        claim = {
            "ClaimAmount": 1250.0, "ClaimDate": "2024-03-10", "PatientAge": 54,
            "PatientGender": "M", "ProviderSpecialty": "Pediatrics", "PatientIncome": 48000.0,
            "PatientMaritalStatus": "Married", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 0,
        }
        rule_res = run_deterministic_fraud_rules(claim)
        triggered_ids = [r["rule_id"] for r in rule_res["triggered_rules"]]
        self.assertIn("RULE_AGE_SPECIALTY_CONCORDANCE", triggered_ids)
        self.assertGreaterEqual(rule_res["high_severity_count"], 1)

        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})
        self.assertTrue(res["requires_human_review"])

    def test_t4_02_high_value_inpatient_surgery_phantom(self):
        """TC-T4-CLIN-02: High-Value Inpatient Surgery Phantom Billing ($24,500 on $28,000 income)."""
        from src.decision_model import ClaimDecisionModel
        from src.preprocessor import transform_single_claim
        import joblib

        # 68-year-old retired female billed $24,500 representing 87.5% of annual income
        claim = {
            "ClaimAmount": 24500.0, "ClaimDate": "2024-01-20", "PatientAge": 68,
            "PatientGender": "F", "ProviderSpecialty": "Cardiology", "PatientIncome": 28000.0,
            "PatientMaritalStatus": "Widowed", "PatientEmploymentStatus": "Retired",
            "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper", "Cluster": 1,
        }
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        lr = joblib.load(APPROACH1_ROOT / "models" / "LogisticRegression.joblib")
        vec = transform_single_claim(claim)
        ml_results = {
            "RandomForest": {"probability": float(rf.predict_proba(vec)[0, 1])},
            "LogisticRegression": {"probability": float(lr.predict_proba(vec)[0, 1])},
        }
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, ml_results, {})
        self.assertEqual(res["verdict"], "ESCALATED_TO_SIU")
        self.assertGreaterEqual(len(res["flagged_indicators"]), 3)

    def test_t4_03_routine_wellness_checkup_true_negative(self):
        """TC-T4-CLIN-03: Routine Outpatient Wellness Checkup (True Negative Control)."""
        from src.decision_model import ClaimDecisionModel
        from src.preprocessor import transform_single_claim
        import joblib

        # 32-year-old employed female billed $380 on $62,000 income (0.6% of income)
        claim = {
            "ClaimAmount": 380.0, "ClaimDate": "2024-04-12", "PatientAge": 32,
            "PatientGender": "F", "ProviderSpecialty": "General Practice", "PatientIncome": 62000.0,
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 0,
        }
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        lr = joblib.load(APPROACH1_ROOT / "models" / "LogisticRegression.joblib")
        vec = transform_single_claim(claim)
        ml_results = {
            "RandomForest": {"probability": float(rf.predict_proba(vec)[0, 1])},
            "LogisticRegression": {"probability": float(lr.predict_proba(vec)[0, 1])},
        }
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, ml_results, {})
        self.assertEqual(res["verdict"], "APPROVED")
        self.assertEqual(len(res["flagged_indicators"]), 0)

    def test_t4_04_routine_claim_frequency_churning(self):
        """TC-T4-CLIN-04: Repetitive Routine Claim Excessive Cost Ratio."""
        from src.decision_model import ClaimDecisionModel
        # Routine visit billed at $4,850 (>10x typical routine wellness checkup of $380)
        claim = {
            "ClaimAmount": 4850.0, "ClaimDate": "2024-05-18", "PatientAge": 45,
            "PatientGender": "M", "ProviderSpecialty": "General Practice", "PatientIncome": 35000.0,
            "PatientMaritalStatus": "Divorced", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Phone", "Cluster": 2,
        }
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})
        self.assertTrue(res["requires_human_review"])

    def test_t4_05_catastrophic_outlier_billing_typo(self):
        """TC-T4-CLIN-05: Catastrophic Out-of-Envelope Outlier ($950,000 claim)."""
        from src.decision_model import ClaimDecisionModel
        from src.preprocessor import transform_single_claim

        claim = {
            "ClaimAmount": 950000.0, "ClaimDate": "2024-02-14", "PatientAge": 82,
            "PatientGender": "M", "ProviderSpecialty": "Orthopedics", "PatientIncome": 22000.0,
            "PatientMaritalStatus": "Widowed", "PatientEmploymentStatus": "Retired",
            "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Phone", "Cluster": 2,
        }
        # Check normalized z-score
        vec = transform_single_claim(claim)[0]
        amount_z = vec[0]
        self.assertGreater(amount_z, 50.0, "Z-score for $950,000 should exceed 50 standard deviations")

        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})

    def test_t4_06_low_income_disproportionate_inpatient(self):
        """TC-T4-CLIN-06: Low-Income Disproportionate Inpatient Diagnostics (74% of income)."""
        from src.decision_model import ClaimDecisionModel
        # 21-year-old student $12,000 income billed $8,900
        claim = {
            "ClaimAmount": 8900.0, "ClaimDate": "2024-06-01", "PatientAge": 21,
            "PatientGender": "F", "ProviderSpecialty": "Neurology", "PatientIncome": 12000.0,
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Student",
            "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper", "Cluster": 1,
        }
        ratio = claim["ClaimAmount"] / claim["PatientIncome"]
        self.assertGreater(ratio, 0.40)

        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})

    def test_t4_07_upcoded_routine_orthopedics(self):
        """TC-T4-CLIN-07: Upcoded Routine Orthopedics Claim ($7,800 billed for routine visit)."""
        from src.preprocessor import transform_single_claim
        from src.xai import explain_single_claim
        import joblib

        claim = {
            "ClaimAmount": 7800.0, "ClaimDate": "2024-07-22", "PatientAge": 40,
            "PatientGender": "M", "ProviderSpecialty": "Orthopedics", "PatientIncome": 75000.0,
            "PatientMaritalStatus": "Married", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 0,
        }
        vec = transform_single_claim(claim)
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        feat_names = (APPROACH1_ROOT / "data" / "processed" / "feature_names.txt").read_text(encoding="utf-8").splitlines()
        dummy_base = np.zeros(29, dtype=np.float32)
        xai_res = explain_single_claim(vec[0], feat_names, dummy_base, rf)
        self.assertIn("attributions", xai_res)
        # Verify ClaimAmount is evaluated in attributions
        attr_features = [a["feature"] for a in xai_res["attributions"]]
        self.assertIn("ClaimAmount", attr_features)

    def test_t4_08_elderly_urgent_cardiac_emergency_control(self):
        """TC-T4-CLIN-08: Elderly Urgent Cardiac Emergency (True Negative / Legitimate Care)."""
        from src.decision_model import ClaimDecisionModel
        from src.preprocessor import transform_single_claim
        import joblib

        # 74-year-old cardiology emergency $4,200 on $45,000 income
        claim = {
            "ClaimAmount": 4200.0, "ClaimDate": "2024-08-05", "PatientAge": 74,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientIncome": 45000.0,
            "PatientMaritalStatus": "Widowed", "PatientEmploymentStatus": "Retired",
            "ClaimType": "Emergency", "ClaimSubmissionMethod": "Online", "Cluster": 1,
        }
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        lr = joblib.load(APPROACH1_ROOT / "models" / "LogisticRegression.joblib")
        vec = transform_single_claim(claim)
        ml_results = {
            "RandomForest": {"probability": float(rf.predict_proba(vec)[0, 1])},
            "LogisticRegression": {"probability": float(lr.predict_proba(vec)[0, 1])},
        }
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication(claim, ml_results, {})
        self.assertNotEqual(res["verdict"], "ESCALATED_TO_SIU")
        self.assertTrue(res["requires_human_review"])


if __name__ == "__main__":
    unittest.main()
