"""
Adversarial Stress-Testing Suite for Model Contracts, Boundaries, and Numeric Stability.
Covers:
  1. submission/scripts/serve.py (/api/predict)
  2. ml-service (/predict, /predict/ml, /predict/dl)
  3. submission/models/baseline/ and submission/models/intake/ checkpoints
  4. Approch-1 and Approch-2-DL checkpoints
  5. Boundaries: extreme numbers, zero values, negative ages/incomes, out-of-range dates
  6. Rejection of NaN / Infinity / corrupted types / extra fields (extra='forbid')
  7. Verification of HTTP 422/400 graceful degradation without HTTP 500 crashes
"""
import copy
import json
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SUBMISSION_DIR = PROJECT_ROOT / "submission"
APPROACH1_DIR = PROJECT_ROOT / "Approch-1"
APPROACH2_DIR = PROJECT_ROOT / "Approch-2-DL"
ML_SERVICE_DIR = PROJECT_ROOT / "ml-service"

# Ensure imports resolve
for p in [str(PROJECT_ROOT), str(SUBMISSION_DIR / "scripts"), str(APPROACH1_DIR), str(APPROACH2_DIR / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)


class TestServeAdversarial(unittest.TestCase):
    """Adversarial challenge tests against submission/scripts/serve.py."""

    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from serve import app
        cls.client = TestClient(app)
        cls.valid_intake_claim = {
            "ClaimAmount": 1250.0,
            "ClaimDate": "2024-03-15",
            "PatientAge": 45,
            "PatientIncome": 65000.0,
            "PatientGender": "F",
            "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
        }
        cls.valid_baseline_claim = {
            **cls.valid_intake_claim,
            "Cluster": 1,
        }

    # --- 1. Schema Enforcement (extra='forbid') ---
    def test_serve_rejects_extra_arbitrary_field(self):
        """Reject unmodeled extra fields with 422."""
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {**self.valid_intake_claim, "malicious_injected_field": "exploit"},
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422, f"Expected 422 on extra field, got {resp.status_code}: {resp.text}")

    def test_serve_rejects_target_leakage_claim_status(self):
        """serve.Claim must strictly reject ClaimStatus with 422."""
        for status in ["Approved", "Denied", "Pending", "unknown"]:
            payload = {
                "scenario": "intake",
                "model": "RandomForest",
                "claim": {**self.valid_intake_claim, "ClaimStatus": status},
            }
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for ClaimStatus={status}, got {resp.status_code}")

    def test_serve_rejects_surrogate_identifiers(self):
        """serve.Claim must reject ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode."""
        forbidden_keys = [
            ("ClaimID", "CLM-999"),
            ("PatientID", "PAT-999"),
            ("ProviderID", "PRV-999"),
            ("DiagnosisCode", "D-123"),
            ("ProcedureCode", "P-456"),
            ("ProviderLocation", "Texas"),
        ]
        for key, val in forbidden_keys:
            payload = {
                "scenario": "intake",
                "model": "RandomForest",
                "claim": {**self.valid_intake_claim, key: val},
            }
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 on surrogate {key}, got {resp.status_code}")

    def test_serve_rejects_extra_top_level_field(self):
        """serve.Request must reject extra top-level fields with 422."""
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": self.valid_intake_claim,
            "injected_extra_root": True,
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422, f"Expected 422 on extra root field, got {resp.status_code}")

    # --- 2. Scenario & Cluster Contract Invariants ---
    def test_serve_intake_rejects_cluster(self):
        """Intake contract forbids Cluster (422)."""
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {**self.valid_intake_claim, "Cluster": 1},
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Intake excludes Cluster", resp.text)

    def test_serve_baseline_requires_cluster(self):
        """Baseline contract requires Cluster (422 if omitted/None)."""
        payload = {
            "scenario": "baseline",
            "model": "RandomForest",
            "claim": self.valid_intake_claim,  # Cluster omitted
        }
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Baseline requires Cluster", resp.text)

    def test_serve_cluster_bounds(self):
        """Cluster must be in 0..3."""
        for invalid_cluster in [-1, 4, 99]:
            payload = {
                "scenario": "baseline",
                "model": "RandomForest",
                "claim": {**self.valid_intake_claim, "Cluster": invalid_cluster},
            }
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for Cluster={invalid_cluster}")

        for valid_cluster in [0, 1, 2, 3]:
            payload = {
                "scenario": "baseline",
                "model": "RandomForest",
                "claim": {**self.valid_intake_claim, "Cluster": valid_cluster},
            }
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200, f"Expected 200 for Cluster={valid_cluster}")
            self.assertTrue(0.0 <= resp.json()["score"] <= 1.0)

    # --- 3. Numeric Boundary & Extreme Values ---
    def test_serve_claim_amount_boundaries(self):
        """Test ClaimAmount boundaries: 0 (valid), negative (422), extreme (valid float)."""
        # Zero amount
        payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimAmount": 0.0}}
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(0.0 <= resp.json()["score"] <= 1.0)

        # Negative amount
        for neg in [-0.01, -1.0, -10000.0]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimAmount": neg}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for ClaimAmount={neg}")

        # Extreme positive amounts (trillion dollars)
        for extreme in [1e6, 1e9, 1e12]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimAmount": extreme}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(np.isfinite(resp.json()["score"]))

    def test_serve_patient_age_boundaries(self):
        """Test PatientAge boundaries: 0 and 120 (valid), -1 and 121 (422)."""
        for valid_age in [0, 1, 45, 119, 120]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "PatientAge": valid_age}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200, f"Expected 200 for PatientAge={valid_age}")

        for invalid_age in [-1, -50, 121, 200]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "PatientAge": invalid_age}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for PatientAge={invalid_age}")

    def test_serve_patient_income_boundaries(self):
        """Test PatientIncome boundaries: 0 (valid), negative (422), extreme positive (valid)."""
        payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "PatientIncome": 0.0}}
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200)

        for neg in [-0.01, -500.0]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "PatientIncome": neg}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for PatientIncome={neg}")

        for big in [1e7, 1e12]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "PatientIncome": big}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200)

    # --- 4. NaN / Infinity Rejection ---
    def test_serve_rejects_string_nan_and_inf_cleanly(self):
        """String 'NaN' or 'Infinity' is rejected with clean HTTP 422."""
        template = json.dumps({
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {**self.valid_intake_claim, "ClaimAmount": "__VAL__"},
        })
        for val in ["NaN", "-NaN", "Infinity", "-Infinity", "inf", "-inf"]:
            body = template.replace('"__VAL__"', f'"{val}"')
            resp = self.client.post("/api/predict", content=body, headers={"Content-Type": "application/json"})
            self.assertEqual(resp.status_code, 422, f"Expected 422 for string '{val}', got {resp.status_code}")

    def test_serve_unquoted_nonfinite_numbers_rejected_without_echo(self):
        """Non-finite JSON numbers return 422 without a server crash or raw input echo."""
        template = json.dumps({
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {**self.valid_intake_claim, "ClaimAmount": "__VAL__"},
        })
        for value in ["NaN", "Infinity", "-Infinity"]:
            with self.subTest(value=value):
                body = template.replace('"__VAL__"', value)
                response = self.client.post("/api/predict", content=body, headers={"Content-Type": "application/json"})
                self.assertEqual(response.status_code, 422)
                detail = response.json()["detail"]
                self.assertTrue(detail)
                self.assertTrue(all("input" not in error and "ctx" not in error for error in detail))
                self.assertEqual(detail[0]["loc"], ["body", "claim", "ClaimAmount"])

    # --- 5. Date Boundaries & Corrupted Formats ---
    def test_serve_date_boundaries(self):
        """Verify handling of leap years, extreme valid dates, and corrupt date formats."""
        # Leap year leap day
        payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimDate": "2024-02-29"}}
        resp = self.client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200)

        # Historical & future dates
        for valid_date in ["1920-01-01", "2050-12-31"]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimDate": valid_date}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200, f"Expected 200 for date {valid_date}")

        # Non-existent calendar days (Feb 30, April 31)
        for invalid_date in ["2024-02-30", "2023-02-29", "2024-04-31", "not-a-date", "2024/01/01", ""]:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, "ClaimDate": invalid_date}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for invalid date '{invalid_date}'")

    # --- 6. Corrupted Categoricals & Types ---
    def test_serve_rejects_corrupted_categoricals(self):
        """Categoricals must strictly match allowed Literal enumerations."""
        corrupted_cases = [
            ("PatientGender", "NonBinary"),
            ("PatientGender", "m"),  # lowercase
            ("ProviderSpecialty", "Dentistry"),
            ("ProviderSpecialty", "Cardiology "),  # trailing whitespace
            ("PatientMaritalStatus", "Divorced "),
            ("PatientEmploymentStatus", "Unemployed!"),
            ("ClaimType", "EmergencyRoom"),
            ("ClaimSubmissionMethod", "CarrierPigeon"),
        ]
        for field, bad_val in corrupted_cases:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, field: bad_val}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for {field}='{bad_val}'")

    def test_serve_rejects_corrupted_data_types(self):
        """Non-convertible data types (lists, dicts, strings for numbers) must yield 422."""
        type_corruptions = [
            ("ClaimAmount", "one thousand"),
            ("ClaimAmount", [1000.0]),
            ("PatientAge", "thirty-five"),
            ("PatientAge", {"age": 45}),
            ("PatientIncome", None),
        ]
        for field, bad_val in type_corruptions:
            payload = {"scenario": "intake", "model": "RandomForest", "claim": {**self.valid_intake_claim, field: bad_val}}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 422, f"Expected 422 for {field}={bad_val}")

    # --- 7. All 8 Models In Both Scenarios ---
    def test_serve_all_models_intake(self):
        """All 8 models run and output valid probability scores [0, 1] under intake scenario."""
        models = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'MLP', 'ResidualMLP', 'CNN1D']
        for m in models:
            payload = {"scenario": "intake", "model": m, "claim": self.valid_intake_claim}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200, f"Model {m} failed under intake: {resp.text}")
            data = resp.json()
            self.assertEqual(data["feature_count"], 28)
            self.assertTrue(0.0 <= data["score"] <= 1.0, f"Model {m} score out of range: {data['score']}")
            self.assertIn("flag_for_review", data)

    def test_serve_all_models_baseline(self):
        """All 8 models run and output valid probability scores [0, 1] under baseline scenario."""
        models = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'MLP', 'ResidualMLP', 'CNN1D']
        for m in models:
            payload = {"scenario": "baseline", "model": m, "claim": self.valid_baseline_claim}
            resp = self.client.post("/api/predict", json=payload)
            self.assertEqual(resp.status_code, 200, f"Model {m} failed under baseline: {resp.text}")
            data = resp.json()
            self.assertEqual(data["feature_count"], 29)
            self.assertTrue(0.0 <= data["score"] <= 1.0, f"Model {m} score out of range: {data['score']}")

    def test_serve_rejects_unknown_model_or_scenario(self):
        """Unknown model or scenario returns 422."""
        payload1 = {"scenario": "unknown_scenario", "model": "RandomForest", "claim": self.valid_intake_claim}
        self.assertEqual(self.client.post("/api/predict", json=payload1).status_code, 422)

        payload2 = {"scenario": "intake", "model": "NonExistentModel", "claim": self.valid_intake_claim}
        self.assertEqual(self.client.post("/api/predict", json=payload2).status_code, 422)


    # --- 8. Malformed Payloads & Syntax Errors ---
    def test_serve_malformed_json_syntax(self):
        """Malformed JSON (unclosed braces, trailing commas, garbage) returns 400 or 422, never 500."""
        malformed_inputs = [
            b'{"scenario": "intake", "claim": {',
            b'{"scenario": "intake", "claim": {"ClaimAmount": 100,}}',
            b'NOT_EVEN_JSON',
            b'',
            b'{"scenario": null}',
        ]
        for bad in malformed_inputs:
            resp = self.client.post("/api/predict", content=bad, headers={"Content-Type": "application/json"})
            self.assertIn(resp.status_code, [400, 422], f"Expected 400/422 for malformed JSON, got {resp.status_code}")

    def test_serve_empty_claim_object(self):
        """Empty claim object {} returns 422 with missing field details."""
        resp = self.client.post("/api/predict", json={"scenario": "intake", "model": "RandomForest", "claim": {}})
        self.assertEqual(resp.status_code, 422)


class TestMlServiceAdversarial(unittest.TestCase):
    """Adversarial challenge tests against ml-service endpoints."""

    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        # Dynamically load ml-service app without polluting global namespace
        import importlib.util
        spec = importlib.util.spec_from_file_location("ml_service_main", ML_SERVICE_DIR / "app" / "main.py")
        mod = importlib.util.module_from_spec(spec)
        orig_sys_path = list(sys.path)
        sys.path.insert(0, str(ML_SERVICE_DIR))
        try:
            spec.loader.exec_module(mod)
            cls.app = mod.app
            cls.client = TestClient(cls.app)
        finally:
            sys.path = orig_sys_path

        cls.valid_claim = {
            "ClaimAmount": 1500.0,
            "ClaimDate": "2024-04-10",
            "PatientAge": 50,
            "PatientIncome": 55000.0,
            "PatientGender": "M",
            "ProviderSpecialty": "Neurology",
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Inpatient",
            "ClaimSubmissionMethod": "Paper",
            "Cluster": 2,
        }

    # --- 1. Schema Enforcement (extra='forbid') ---
    def test_ml_service_rejects_unmodeled_extra_fields(self):
        """ml-service ClaimInput has extra='forbid' and must reject unexpected keys with 422."""
        payload = {**self.valid_claim, "unauthorized_column": "exploit"}
        resp = self.client.post("/predict/ml", json=payload)
        self.assertEqual(resp.status_code, 422)

    def test_ml_service_accepts_and_strips_metadata_identifiers(self):
        """ml-service accepts ClaimStatus and identifiers as metadata, stripping them from model."""
        payload = {
            **self.valid_claim,
            "ClaimStatus": "Denied",
            "ClaimID": "CLM-1234",
            "PatientID": "PAT-5678",
            "ProviderID": "PRV-9999",
            "DiagnosisCode": "D001",
            "ProcedureCode": "P001",
            "ProviderLocation": "Rural",
        }
        resp = self.client.post("/predict/ml", json=payload)
        self.assertEqual(resp.status_code, 200, f"Failed: {resp.text}")
        data = resp.json()
        self.assertIn("ClaimStatus", data["excluded_input_fields"])
        self.assertIn("ClaimID", data["excluded_input_fields"])
        self.assertIn("PatientID", data["excluded_input_fields"])

    def test_ml_service_claim_status_invariance(self):
        """Score must be mathematically identical regardless of ClaimStatus."""
        scores = []
        for status in [None, "Approved", "Denied", "Pending"]:
            payload = copy.deepcopy(self.valid_claim)
            if status is not None:
                payload["ClaimStatus"] = status
            resp = self.client.post("/predict/ml", json=payload)
            self.assertEqual(resp.status_code, 200)
            scores.append(resp.json()["fraud_score"])
        self.assertTrue(all(np.isclose(scores[0], s, atol=1e-7) for s in scores))

    def test_ml_service_rejects_invalid_claim_status(self):
        """Invalid ClaimStatus value must be rejected with 422."""
        payload = {**self.valid_claim, "ClaimStatus": "Fraudulent"}
        resp = self.client.post("/predict/ml", json=payload)
        self.assertEqual(resp.status_code, 422)

    # --- 2. NaN / Infinity Rejection ---
    def test_ml_service_nan_inf_rejection_no_crash(self):
        """NaN and Infinity in ml-service payload must return 422, never crash (500)."""
        template = json.dumps({**self.valid_claim, "ClaimAmount": "__VAL__"})
        for val in ['"NaN"', '"Infinity"', 'NaN', 'Infinity']:
            body = template.replace('"__VAL__"', val)
            resp = self.client.post("/predict/ml", content=body, headers={"Content-Type": "application/json"})
            self.assertIn(resp.status_code, [400, 422], f"Expected 400 or 422 for {val}, got {resp.status_code}")

    # --- 3. Numeric Boundaries ---
    def test_ml_service_negative_amount_and_age(self):
        """Negative ClaimAmount, negative PatientAge, or Age > 120 must return 422."""
        for neg_amt in [-1.0, -100.0]:
            self.assertEqual(self.client.post("/predict/ml", json={**self.valid_claim, "ClaimAmount": neg_amt}).status_code, 422)

        for bad_age in [-1, 121, 200]:
            self.assertEqual(self.client.post("/predict/ml", json={**self.valid_claim, "PatientAge": bad_age}).status_code, 422)

    def test_ml_service_all_classical_models(self):
        """All classical models in ml-service run and return valid prediction."""
        models = ["LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"]
        for m in models:
            resp = self.client.post(f"/predict/ml?model={m}", json=self.valid_claim)
            self.assertEqual(resp.status_code, 200, f"Model {m} failed: {resp.text}")
            data = resp.json()
            self.assertIn(data["prediction"], ["Fraud", "Legitimate"])
            self.assertTrue(0.0 <= data["fraud_score"] <= 1.0)

    def test_ml_service_all_dl_models(self):
        """All DL models in ml-service run and return valid prediction."""
        models = ["MLP", "ResidualMLP", "CNN1D", "TabTransformer", "Autoencoder"]
        for m in models:
            resp = self.client.post(f"/predict/dl?model={m}", json=self.valid_claim)
            self.assertEqual(resp.status_code, 200, f"DL model {m} failed: {resp.text}")
            data = resp.json()
            self.assertIn(data["prediction"], ["Fraud", "Legitimate"])
            self.assertTrue(0.0 <= data["fraud_score"] <= 1.0)


class TestDirectCheckpointsAdversarial(unittest.TestCase):
    """Direct stress-testing of model checkpoints and preprocessors under extreme conditions."""

    def test_baseline_preprocessor_extreme_floats(self):
        """Preprocessor produces finite float32 arrays on extreme numbers without NaN/Inf."""
        import joblib
        from common import frame
        prep = joblib.load(SUBMISSION_DIR / "models" / "baseline" / "preprocessor.joblib")
        df = pd.DataFrame([{
            "ClaimAmount": 1e12,
            "ClaimDate": "2024-01-01",
            "PatientAge": 120,
            "PatientIncome": 1e12,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 3,
        }])
        clean_df = frame(df)
        vec = prep.transform(clean_df).astype("float32")
        self.assertEqual(vec.shape, (1, 29))
        self.assertTrue(np.all(np.isfinite(vec)), f"Non-finite values found in vector: {vec}")

    def test_intake_preprocessor_zero_values(self):
        """Intake preprocessor handles all-zero numeric features cleanly."""
        import joblib
        from common import frame
        prep = joblib.load(SUBMISSION_DIR / "models" / "intake" / "preprocessor.joblib")
        df = pd.DataFrame([{
            "ClaimAmount": 0.0,
            "ClaimDate": "2024-01-01",
            "PatientAge": 0,
            "PatientIncome": 0.0,
            "PatientGender": "F",
            "ProviderSpecialty": "Pediatrics",
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Student",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
        }])
        clean_df = frame(df)
        vec = prep.transform(clean_df).astype("float32")
        self.assertEqual(vec.shape, (1, 28))
        self.assertTrue(np.all(np.isfinite(vec)))

    def test_checkpoints_reject_dimension_mismatch(self):
        """Models reject feature dimension mismatches (e.g. passing 28 features to 29-feature model)."""
        import joblib
        import torch
        from common import load_model, scores

        # Test classical
        rf_baseline = joblib.load(SUBMISSION_DIR / "models" / "baseline" / "RandomForest.joblib")
        x_28 = np.zeros((1, 28), dtype=np.float32)
        with self.assertRaises((ValueError, Exception)):
            rf_baseline.predict_proba(x_28)

        # Test neural
        mlp_baseline = load_model("baseline", "MLP")
        x_28_tensor = torch.zeros(1, 28, dtype=torch.float32)
        with self.assertRaises((RuntimeError, ValueError)):
            with torch.inference_mode():
                mlp_baseline(x_28_tensor)

    def test_pytorch_cpu_bounding_and_eval_mode(self):
        """PyTorch models run on CPU with bounded threads and deterministic eval mode."""
        import torch
        from common import load_model
        torch.set_num_threads(2)

        for scenario in ["baseline", "intake"]:
            dim = 29 if scenario == "baseline" else 28
            dummy_x = torch.zeros(1, dim, dtype=torch.float32)
            for m in ["MLP", "ResidualMLP", "CNN1D"]:
                net = load_model(scenario, m)
                self.assertFalse(net.training, f"Model {m} was not in eval mode")
                with torch.inference_mode():
                    out1 = net(dummy_x)
                    out2 = net(dummy_x)
                self.assertTrue(torch.allclose(out1, out2), f"Model {m} output is non-deterministic")
                prob = torch.sigmoid(out1).item()
                self.assertTrue(0.0 <= prob <= 1.0, f"Sigmoid output {prob} not in [0, 1]")

    def test_approch2_dl_advanced_models_eval(self):
        """All 5 models in Approch-2-DL execute forward pass cleanly on CPU."""
        import torch
        from dl_common import MLP
        from submission_models import ResidualMLP, CNN1D
        from dl_advanced_models import TabTransformer, Autoencoder

        models = [
            (MLP(29), APPROACH2_DIR / "models" / "mlp" / "mlp_best.pt"),
            (ResidualMLP(29), APPROACH2_DIR / "models" / "residualmlp" / "residualmlp_best.pt"),
            (CNN1D(29), APPROACH2_DIR / "models" / "cnn1d" / "cnn1d_best.pt"),
            (TabTransformer(29), APPROACH2_DIR / "models" / "tabtransformer" / "tabtransformer_best.pt"),
            (Autoencoder(29), APPROACH2_DIR / "models" / "autoencoder" / "autoencoder_best.pt"),
        ]

        dummy_x = torch.randn(2, 29, dtype=torch.float32)
        for model, path in models:
            ckpt = torch.load(path, map_location="cpu", weights_only=True)
            model.load_state_dict(ckpt["model_state_dict"])
            model.eval()
            with torch.inference_mode():
                out = model(dummy_x)
            if isinstance(model, Autoencoder):
                self.assertEqual(out.shape, torch.Size([2]), "Autoencoder output shape mismatch")
                self.assertTrue(torch.all(out >= 0.0), "Autoencoder reconstruction error must be non-negative")
            else:
                self.assertIn(out.shape, [(2, 1), (2,), torch.Size([2, 1]), torch.Size([2])], f"{type(model).__name__} output shape mismatch: {out.shape}")


    def test_approch1_models_direct_stress(self):
        """All 6 classical models in Approch-1 load and score clean on extreme inputs."""
        import joblib
        from src.preprocessor import transform_single_claim
        models = ["DenseMLP", "GradientBoosting", "LogisticRegression", "RandomForest", "SVM", "XGBoost"]
        claim = {
            "ClaimAmount": 10000000.0, "ClaimDate": "2024-05-01", "PatientAge": 99, "PatientIncome": 250000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Emergency", "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
        }
        x = transform_single_claim(claim)
        self.assertEqual(x.shape, (1, 29))
        for m in models:
            clf = joblib.load(APPROACH1_DIR / "models" / f"{m}.joblib")
            if hasattr(clf, "predict_proba"):
                score = clf.predict_proba(x)[0, 1]
            else:
                from scipy.special import expit
                score = float(expit(clf.decision_function(x)[0]))
            self.assertTrue(0.0 <= score <= 1.0, f"Approch-1 model {m} produced out of bounds score: {score}")

    def test_model_heterogeneous_nan_behavior_and_need_for_pydantic_firewall(self):
        """Empirically demonstrates why Pydantic allow_inf_nan=False is mandatory at API boundary:
        - Linear/Kernel models (LogisticRegression, SVM) strictly reject NaN with ValueError.
        - Tree ensembles (RandomForest, XGBoost, GradientBoosting) silently swallow NaN and output scores.
        Without the API schema firewall, half the ensemble crashes while the other half silently mispredicts.
        """
        import joblib
        x_nan = np.full((1, 29), np.nan, dtype=np.float32)

        # 1. Models that strictly reject NaN with ValueError
        for strict_m in ["LogisticRegression", "SVM"]:
            clf = joblib.load(SUBMISSION_DIR / "models" / "baseline" / f"{strict_m}.joblib")
            with self.assertRaises(ValueError):
                if hasattr(clf, "predict_proba"):
                    clf.predict_proba(x_nan)
                else:
                    clf.decision_function(x_nan)

        # 2. Models that natively tolerate NaN (silent degradation risk)
        for tolerant_m in ["RandomForest", "XGBoost", "GradientBoosting"]:
            clf = joblib.load(SUBMISSION_DIR / "models" / "baseline" / f"{tolerant_m}.joblib")
            scores = clf.predict_proba(x_nan)
            self.assertEqual(scores.shape, (1, 2))
            self.assertTrue(0.0 <= scores[0, 1] <= 1.0)


if __name__ == "__main__":
    unittest.main()
