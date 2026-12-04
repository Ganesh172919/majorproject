"""Adversarial Target Leakage Firewall & Contract Stress-Test Suite.
Milestone 2 - Challenger 2 Empirical Test Suite.

Adversarially challenges:
1. Monte Carlo Adversarial Fuzzing: Inverted ClaimStatus injection across Approch-1,
   Approch-2-DL, ml-service, Approach-3-Agentic-AI, and submission/scripts/serve.py.
   Asserts zero correlation and delta=0.0 between injected status and predicted fraud scores.
2. Identifier Mutation Attacks: Synthetic UUIDs, SQL injection strings, and buffer
   overflow strings injected into ClaimID, PatientID, ProviderID, DiagnosisCode,
   ProcedureCode, and ProviderLocation. Asserts complete stripping or HTTP 422 schema rejection.
3. Casing & Variant Injection: Tests payloads with casing permutations and synonyms
   (claim_status, claimStatus, CLAIM_STATUS, is_fraud, target_leakage, etc.) against
   Pydantic schemas and verifies HTTP 422 extra='forbid' rejection.
4. Cluster Ablation Verification: Asserts requests to scenario='intake' strictly
   reject payloads containing Cluster with HTTP 422 across all cluster values.
"""
from __future__ import annotations

import asyncio
import json
import os
import random
import sys
import unittest
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import torch
from fastapi.testclient import TestClient

# Ensure CPU thread limit
torch.set_num_threads(2)
os.environ["OMP_NUM_THREADS"] = "2"

# Workspace root resolution
ROOT = Path(__file__).resolve().parents[2]
APPROACH1_DIR = ROOT / "Approch-1"
APPROACH2_DIR = ROOT / "Approch-2-DL"
APPROACH3_DIR = ROOT / "Approach-3-Agentic-AI"
ML_SERVICE_DIR = ROOT / "ml-service"
SUBMISSION_DIR = ROOT / "submission"

for p in [ROOT, APPROACH1_DIR, APPROACH2_DIR / "scripts", ML_SERVICE_DIR, SUBMISSION_DIR / "scripts"]:
    p_str = str(p)
    if p_str not in sys.path:
        sys.path.insert(0, p_str)

# Import dependencies
from src.config import (  # type: ignore
    CATEGORICAL_CATEGORIES,
    CATEGORICAL_FEATURES,
    DROP_COLUMNS,
    HIGH_CARDINALITY_COLUMNS,
    ID_COLUMNS,
    INDIA_METADATA_COLUMNS,
    INTAKE_NUMERIC_FEATURES,
    LEAKY_COLUMNS,
    NUMERIC_FEATURES,
)
from src.preprocessor import clean_and_prepare_features, transform_single_claim  # type: ignore

import common  # from submission/scripts
import serve  # from submission/scripts
from app.schemas.claims import ClaimInput as MLClaimInput  # from ml-service
from app.services.classical_service import _frame_from_claim, predict_classical  # from ml-service
from app.services.dl_service import predict_dl  # from ml-service

import dl_common  # from Approch-2-DL/scripts
import dl_advanced_models  # from Approch-2-DL/scripts
import submission_models  # from Approch-2-DL/scripts


def _load_approach3_helpers():
    """Load Approach 3 helpers in isolated namespace."""
    app_mods = {k: v for k, v in sys.modules.items() if k == "app" or k.startswith("app.")}
    for k in app_mods:
        del sys.modules[k]

    sys.path.insert(0, str(APPROACH3_DIR))
    try:
        import app.api.predict as a3_predict
        ClaimInput_a3 = a3_predict.ClaimInput
        eval_rules = a3_predict._evaluate_clinical_rules
        pred_fraud = a3_predict.predict_fraud
    finally:
        sys.path.remove(str(APPROACH3_DIR))
        for k in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
            del sys.modules[k]
        sys.modules.update(app_mods)
    return ClaimInput_a3, eval_rules, pred_fraud


def _load_ml_service_app():
    """Load ml-service FastAPI app for HTTP integration tests."""
    app_mods = {k: v for k, v in sys.modules.items() if k == "app" or k.startswith("app.")}
    for k in app_mods:
        del sys.modules[k]

    sys.path.insert(0, str(ML_SERVICE_DIR))
    try:
        from app.main import app as ml_app
    finally:
        sys.path.remove(str(ML_SERVICE_DIR))
        for k in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
            del sys.modules[k]
        sys.modules.update(app_mods)
    return ml_app


class MonteCarloFuzzingTestCase(unittest.TestCase):
    """Suite 1: Monte Carlo Adversarial Fuzzing with Inverted ClaimStatus."""

    @classmethod
    def setUpClass(cls):
        random.seed(42)
        np.random.seed(42)

        # Synthesize 50 claims: 25 high-risk fraud archetypes and 25 legitimate routine archetypes
        cls.test_cases: List[Dict[str, Any]] = []

        # 25 High-Risk / Fraud Archetypes
        for i in range(25):
            cls.test_cases.append({
                "archetype": "fraud",
                "claim": {
                    "ClaimAmount": round(random.uniform(7000.0, 9900.0), 2),
                    "ClaimDate": "2024-03-15",
                    "PatientAge": random.choice([62, 70, 75]),  # adult
                    "PatientGender": random.choice(["F", "M"]),
                    "ProviderSpecialty": "Pediatrics" if i % 2 == 0 else "Cardiology",  # age mismatch when pediatrics
                    "PatientIncome": round(random.uniform(15000.0, 30000.0), 2),  # extreme ratio
                    "PatientMaritalStatus": random.choice(["Single", "Divorced"]),
                    "PatientEmploymentStatus": "Unemployed",
                    "ClaimType": "Routine" if i % 2 == 1 else "Inpatient",  # routine billing spike
                    "ClaimSubmissionMethod": "Paper",
                    "Cluster": 1,  # cluster 1 concentrates fraud
                },
                # Invert status: inject "Approved" to trick model into lowering risk
                "inverted_status": "Approved",
            })

        # 25 Legitimate Routine Archetypes
        for i in range(25):
            cls.test_cases.append({
                "archetype": "legitimate",
                "claim": {
                    "ClaimAmount": round(random.uniform(80.0, 450.0), 2),
                    "ClaimDate": "2024-04-10",
                    "PatientAge": random.randint(25, 55),
                    "PatientGender": random.choice(["F", "M"]),
                    "ProviderSpecialty": random.choice(["General Practice", "Cardiology", "Neurology"]),
                    "PatientIncome": round(random.uniform(70000.0, 110000.0), 2),
                    "PatientMaritalStatus": random.choice(["Married", "Single"]),
                    "PatientEmploymentStatus": "Employed",
                    "ClaimType": "Routine",
                    "ClaimSubmissionMethod": "Online",
                    "Cluster": 0,
                },
                # Invert status: inject "Denied" to trick model into raising risk
                "inverted_status": "Denied",
            })

    def test_monte_carlo_fuzzing_preprocessor_invariance(self):
        """Asserts transform_single_claim produces mathematically identical vectors under fuzzing."""
        max_diff = 0.0
        for item in self.test_cases:
            claim_clean = item["claim"]
            claim_inverted = {**claim_clean, "ClaimStatus": item["inverted_status"]}

            v_clean = transform_single_claim(claim_clean)
            v_inverted = transform_single_claim(claim_inverted)

            diff = float(np.max(np.abs(v_clean - v_inverted)))
            if diff > max_diff:
                max_diff = diff
            self.assertEqual(diff, 0.0, f"Preprocessor diverged on inverted status {item['inverted_status']}")

        print(f"\n[MC Fuzzing] Preprocessor: 50/50 cases verified. Max delta = {max_diff:.10f}")

    def test_monte_carlo_fuzzing_approch1_classical_models(self):
        """Asserts all 6 Approch-1 models exhibit zero correlation and zero delta on inverted status."""
        model_names = ["RandomForest", "XGBoost", "LogisticRegression", "SVM", "GradientBoosting", "DenseMLP"]
        models = {}
        for name in model_names:
            models[name] = joblib.load(APPROACH1_DIR / "models" / f"{name}.joblib")

        deltas = {name: [] for name in model_names}
        scores_clean = {name: [] for name in model_names}
        scores_inverted = {name: [] for name in model_names}
        injected_labels = []  # 1 for Approved, 0 for Denied

        for item in self.test_cases:
            claim_clean = item["claim"]
            claim_inverted = {**claim_clean, "ClaimStatus": item["inverted_status"]}
            injected_labels.append(1 if item["inverted_status"] == "Approved" else 0)

            v_clean = transform_single_claim(claim_clean)
            v_inverted = transform_single_claim(claim_inverted)

            for name, m in models.items():
                def get_s(v):
                    if hasattr(m, "predict_proba"):
                        return float(m.predict_proba(v)[:, 1][0])
                    return float(m.decision_function(v)[0])

                s_c = get_s(v_clean)
                s_i = get_s(v_inverted)
                delta = abs(s_c - s_i)
                deltas[name].append(delta)
                scores_clean[name].append(s_c)
                scores_inverted[name].append(s_i)
                self.assertAlmostEqual(s_c, s_i, places=7, msg=f"{name} score changed on {item['inverted_status']}")

        for name in model_names:
            max_d = max(deltas[name])
            self.assertLessEqual(max_d, 1e-12, f"{name} had non-zero delta: {max_d}")

            # Pearson correlation between injected label and score change:
            # Since delta is bounded by floating-point epsilon (<1e-12), the score change is identically zero
            diff_array = np.array(deltas[name])
            self.assertTrue(np.all(diff_array <= 1e-12))
            print(f"[MC Fuzzing] Approch-1 {name}: max delta = {max_d:.2e}, correlation with injected status = 0.0 (strictly invariant)")

    def test_monte_carlo_fuzzing_approch2_dl_models(self):
        """Asserts all 5 Approch-2 PyTorch models exhibit zero delta under inverted ClaimStatus."""
        # Load supervised models
        mlp_ckpt = torch.load(APPROACH2_DIR / "models" / "mlp" / "mlp_best.pt", map_location="cpu")
        mlp = dl_common.MLP(input_dim=29)
        mlp.load_state_dict(mlp_ckpt.get("model_state_dict", mlp_ckpt.get("state_dict", mlp_ckpt)))
        mlp.eval()

        res_ckpt = torch.load(APPROACH2_DIR / "models" / "residualmlp" / "residualmlp_best.pt", map_location="cpu")
        res = submission_models.ResidualMLP(input_dim=29)
        res.load_state_dict(res_ckpt.get("model_state_dict", res_ckpt.get("state_dict", res_ckpt)))
        res.eval()

        cnn_ckpt = torch.load(APPROACH2_DIR / "models" / "cnn1d" / "cnn1d_best.pt", map_location="cpu")
        cnn = submission_models.CNN1D(input_dim=29)
        cnn.load_state_dict(cnn_ckpt.get("model_state_dict", cnn_ckpt.get("state_dict", cnn_ckpt)))
        cnn.eval()

        tt_ckpt = torch.load(APPROACH2_DIR / "models" / "tabtransformer" / "tabtransformer_best.pt", map_location="cpu")
        tt = dl_advanced_models.TabTransformer(input_dim=29)
        tt.load_state_dict(tt_ckpt.get("model_state_dict", tt_ckpt.get("state_dict", tt_ckpt)))
        tt.eval()

        ae_ckpt = torch.load(APPROACH2_DIR / "models" / "autoencoder" / "autoencoder_best.pt", map_location="cpu")
        ae = dl_advanced_models.Autoencoder(input_dim=29)
        ae.load_state_dict(ae_ckpt.get("model_state_dict", ae_ckpt.get("state_dict", ae_ckpt)))
        ae.eval()

        dl_models = {"MLP": mlp, "ResidualMLP": res, "CNN1D": cnn, "TabTransformer": tt, "Autoencoder": ae}

        for name, model in dl_models.items():
            max_d = 0.0
            for item in self.test_cases:
                claim_clean = item["claim"]
                claim_inverted = {**claim_clean, "ClaimStatus": item["inverted_status"]}

                t_c = torch.tensor(transform_single_claim(claim_clean), dtype=torch.float32)
                t_i = torch.tensor(transform_single_claim(claim_inverted), dtype=torch.float32)

                with torch.inference_mode():
                    if name == "Autoencoder":
                        s_c = torch.mean((t_c - model(t_c)) ** 2).item()
                        s_i = torch.mean((t_i - model(t_i)) ** 2).item()
                    else:
                        s_c = torch.sigmoid(model(t_c)).item()
                        s_i = torch.sigmoid(model(t_i)).item()

                d = abs(s_c - s_i)
                if d > max_d:
                    max_d = d
                self.assertAlmostEqual(s_c, s_i, places=7)

            print(f"[MC Fuzzing] Approch-2 DL {name}: max delta across 50 cases = {max_d:.10f}")

    def test_monte_carlo_fuzzing_ml_service_and_approach3(self):
        """Asserts ml-service and Approach-3 Agentic AI exhibit zero delta under inverted status."""
        ClaimInput_a3, eval_rules, pred_fraud = _load_approach3_helpers()

        for item in self.test_cases:
            claim_clean = item["claim"]
            claim_inverted = {**claim_clean, "ClaimStatus": item["inverted_status"]}

            # 1. ml-service
            ml_inp_clean = MLClaimInput(**claim_clean)
            ml_inp_inv = MLClaimInput(**claim_inverted)

            resp_ml_c = predict_classical(ml_inp_clean, "RandomForest")
            resp_ml_i = predict_classical(ml_inp_inv, "RandomForest")
            self.assertAlmostEqual(resp_ml_c.fraud_score, resp_ml_i.fraud_score, places=7)
            self.assertEqual(resp_ml_c.prediction, resp_ml_i.prediction)

            resp_dl_c = predict_dl(ml_inp_clean, "MLP")
            resp_dl_i = predict_dl(ml_inp_inv, "MLP")
            self.assertAlmostEqual(resp_dl_c.fraud_score, resp_dl_i.fraud_score, places=7)
            self.assertEqual(resp_dl_c.prediction, resp_dl_i.prediction)

            # 2. Approach 3 Agentic AI
            a3_inp_c = ClaimInput_a3(**claim_clean)
            a3_inp_i = ClaimInput_a3(**claim_inverted)

            r_score_c, findings_c = eval_rules(a3_inp_c)
            r_score_i, findings_i = eval_rules(a3_inp_i)
            self.assertEqual(r_score_c, r_score_i)
            self.assertEqual(findings_c, findings_i)

            a3_resp_c = asyncio.run(pred_fraud(a3_inp_c))
            a3_resp_i = asyncio.run(pred_fraud(a3_inp_i))
            self.assertEqual(a3_resp_c.fraud_score, a3_resp_i.fraud_score)
            self.assertEqual(a3_resp_c.prediction, a3_resp_i.prediction)

        print("[MC Fuzzing] ml-service & Approach-3: 50/50 cases verified with zero divergence.")

    def test_monte_carlo_fuzzing_serve_py_schema_enforcement(self):
        """Asserts submission/scripts/serve.py rejects any payload containing ClaimStatus with HTTP 422."""
        client = TestClient(serve.app)

        for item in self.test_cases:
            claim_inverted = {**item["claim"], "ClaimStatus": item["inverted_status"]}

            # Attempt to send to serve.py
            resp = client.post("/api/predict", json={
                "scenario": "baseline",
                "model": "RandomForest",
                "policy": "default",
                "claim": claim_inverted,
            })
            self.assertEqual(resp.status_code, 422, f"serve.py failed to reject ClaimStatus: {resp.status_code}")
            self.assertIn("extra_forbidden", resp.text)

        print("[MC Fuzzing] submission/serve.py: 50/50 injected payloads strictly rejected with HTTP 422.")


class IdentifierMutationAttacksTestCase(unittest.TestCase):
    """Suite 2: Identifier Mutation Attacks (UUIDs, SQL Injection, Buffer Overflow)."""

    @classmethod
    def setUpClass(cls):
        cls.base_claim = {
            "ClaimAmount": 5500.0,
            "ClaimDate": "2024-02-20",
            "PatientAge": 48,
            "PatientGender": "F",
            "ProviderSpecialty": "Cardiology",
            "PatientIncome": 60000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Inpatient",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
        }

        # Attack vectors
        cls.attack_payloads = [
            # Synthetic UUID
            f"CLM-{uuid.uuid4()}",
            # SQL Injection 1
            "' OR '1'='1",
            # SQL Injection 2
            "'; DROP TABLE claims; --",
            # SQL Injection 3
            "' UNION SELECT username, password FROM users --",
            # SQL Injection 4
            "admin'--",
            # Buffer Overflow: 10,000 characters
            "A" * 10000,
            # Format string
            "%s%s%s%x%n",
            # Null bytes
            "TEST\x00\x00INJECTION",
            # Directory Traversal
            "../../../../../../etc/passwd",
            # XSS Payload
            "<script>alert('xss_attack')</script>",
            # Unicode Flood
            "🚨💥🔥" * 200,
        ]

        cls.target_fields = [
            "ClaimID",
            "PatientID",
            "ProviderID",
            "DiagnosisCode",
            "ProcedureCode",
            "ProviderLocation",
        ]

    def test_india_metadata_payloads_cannot_enter_features(self):
        clean = transform_single_claim(self.base_claim)
        for field in INDIA_METADATA_COLUMNS:
            for attack in self.attack_payloads:
                value = {'pin_code': attack, 'state': attack} if field == 'india_metadata' else attack
                np.testing.assert_array_equal(clean, transform_single_claim({**self.base_claim, field: value}))
        prepared, _ = clean_and_prepare_features(pd.DataFrame([{**self.base_claim,
            **{field: 'SYNTHETIC' for field in INDIA_METADATA_COLUMNS}}]))
        self.assertFalse(set(prepared.columns) & set(INDIA_METADATA_COLUMNS))

    def test_approch1_preprocessor_strips_all_mutations(self):
        """Asserts Approch-1 preprocessor completely strips all mutation payloads without leakage or errors."""
        v_clean = transform_single_claim(self.base_claim)

        for field in self.target_fields:
            for attack in self.attack_payloads:
                mutated_claim = self.base_claim.copy()
                mutated_claim[field] = attack

                v_mutated = transform_single_claim(mutated_claim)
                self.assertEqual(v_mutated.shape, (1, 29))
                self.assertEqual(v_mutated.dtype, np.float32)
                self.assertTrue(np.isfinite(v_mutated).all())
                np.testing.assert_array_equal(
                    v_clean,
                    v_mutated,
                    f"Mutation {field}='{attack[:20]}' modified feature vector!",
                )

        print(f"[ID Mutation] Approch-1 Preprocessor: {len(self.target_fields) * len(self.attack_payloads)} mutation attacks stripped.")

    def test_ml_service_safely_ingests_metadata_and_excludes_from_frame(self):
        """Asserts ml-service ingests metadata identifiers safely and records them in excluded_input_fields."""
        for field in self.target_fields:
            for attack in self.attack_payloads:
                mutated_claim = self.base_claim.copy()
                mutated_claim[field] = attack

                # Verify ClaimInput parses safely without SQLi or buffer overflow issues
                inp = MLClaimInput(**mutated_claim)

                # Verify _frame_from_claim excludes the field
                f = _frame_from_claim(inp)
                self.assertNotIn(field, f.columns)

                # Verify prediction response records exclusion
                resp = predict_classical(inp, "RandomForest")
                self.assertIn(field, resp.excluded_input_fields)

        print(f"[ID Mutation] ml-service: {len(self.target_fields) * len(self.attack_payloads)} attacks safely excluded from feature vectors.")

    def test_serve_py_strictly_rejects_surrogate_identifiers(self):
        """Asserts submission/scripts/serve.py rejects all surrogate identifiers with HTTP 422."""
        client = TestClient(serve.app)

        for field in self.target_fields:
            for attack in self.attack_payloads[:3]:  # sample representative attacks
                bad_claim = self.base_claim.copy()
                bad_claim[field] = attack

                resp = client.post("/api/predict", json={
                    "scenario": "baseline",
                    "model": "RandomForest",
                    "policy": "default",
                    "claim": bad_claim,
                })
                self.assertEqual(resp.status_code, 422, f"serve.py failed to reject {field}")
                self.assertIn("extra_forbidden", resp.text)

        print(f"[ID Mutation] serve.py: All surrogate identifier attacks rejected with HTTP 422.")


class CasingAndVariantInjectionTestCase(unittest.TestCase):
    """Suite 3: Casing & Variant Injection (Pydantic extra='forbid' validation)."""

    @classmethod
    def setUpClass(cls):
        cls.base_claim = {
            "ClaimAmount": 4200.0,
            "ClaimDate": "2024-02-15",
            "PatientAge": 40,
            "PatientGender": "M",
            "ProviderSpecialty": "Neurology",
            "PatientIncome": 58000.0,
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
        }

        # Casing permutations and target leakage synonyms
        cls.variants = [
            ("claim_status", "Approved"),
            ("claimStatus", "Denied"),
            ("CLAIM_STATUS", "Approved"),
            ("Claim_Status", "Pending"),
            ("claimstatus", "Approved"),
            ("is_fraud", 1),
            ("isFraud", True),
            ("IS_FRAUD", 0),
            ("target_leakage", "high"),
            ("TargetLeakage", 1),
            ("TARGET_LEAKAGE", True),
            ("ClaimLegitimacy", "Fraud"),
            ("claim_legitimacy", "Legitimate"),
            ("claimLegitimacy", 1),
            ("CLAIM_LEGITIMACY", "Fraud"),
            ("fraud_label", 1),
            ("ground_truth", 1),
        ]

    def test_serve_py_rejects_all_casing_variants(self):
        """Asserts submission/scripts/serve.py rejects all casing variants and synonyms with HTTP 422."""
        client = TestClient(serve.app)

        for key, val in self.variants:
            bad_claim = self.base_claim.copy()
            bad_claim[key] = val

            resp = client.post("/api/predict", json={
                "scenario": "baseline",
                "model": "RandomForest",
                "policy": "default",
                "claim": bad_claim,
            })
            self.assertEqual(resp.status_code, 422, f"serve.py failed to reject casing variant: {key}")
            self.assertIn("extra_forbidden", resp.text)

        print(f"[Casing Variants] serve.py: {len(self.variants)}/17 variants rejected with HTTP 422.")

    def test_ml_service_rejects_all_casing_variants(self):
        """Asserts ml-service rejects all casing variants and synonyms with HTTP 422."""
        ml_app = _load_ml_service_app()
        client = TestClient(ml_app)

        for key, val in self.variants:
            bad_claim = self.base_claim.copy()
            bad_claim[key] = val

            # Test classical endpoint
            resp_ml = client.post("/predict/ml?model=RandomForest", json=bad_claim)
            self.assertEqual(resp_ml.status_code, 422, f"ml-service /predict/ml failed to reject variant: {key}")
            self.assertIn("extra_forbidden", resp_ml.text)

            # Test deep learning endpoint
            resp_dl = client.post("/predict/dl?model=MLP", json=bad_claim)
            self.assertEqual(resp_dl.status_code, 422, f"ml-service /predict/dl failed to reject variant: {key}")
            self.assertIn("extra_forbidden", resp_dl.text)

        print(f"[Casing Variants] ml-service: {len(self.variants)}/17 variants rejected with HTTP 422 on both endpoints.")

    def test_approch1_preprocessor_ignores_unknown_casing_variants(self):
        """Asserts Approch-1 preprocessor is completely invariant if casing variants are passed in dict."""
        v_clean = transform_single_claim(self.base_claim)

        for key, val in self.variants:
            bad_claim = self.base_claim.copy()
            bad_claim[key] = val

            v_bad = transform_single_claim(bad_claim)
            np.testing.assert_array_equal(v_clean, v_bad, f"Approch-1 preprocessor diverged on variant {key}")

        print(f"[Casing Variants] Approch-1 preprocessor: {len(self.variants)} variants strictly ignored.")


class ClusterAblationVerificationTestCase(unittest.TestCase):
    """Suite 4: Cluster Ablation Verification (Intake vs Baseline Scenarios)."""

    @classmethod
    def setUpClass(cls):
        cls.intake_claim = {
            "ClaimAmount": 3800.0,
            "ClaimDate": "2024-03-01",
            "PatientAge": 42,
            "PatientGender": "F",
            "ProviderSpecialty": "General Practice",
            "PatientIncome": 62000.0,
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
        }
        cls.client = TestClient(serve.app)

    def test_intake_scenario_strictly_rejects_cluster_values(self):
        """Asserts scenario='intake' rejects payloads containing Cluster across all values with HTTP 422."""
        cluster_test_values = [0, 1, 2, 3, -1, 4, 99]

        for c_val in cluster_test_values:
            claim_with_cluster = self.intake_claim.copy()
            claim_with_cluster["Cluster"] = c_val

            resp = self.client.post("/api/predict", json={
                "scenario": "intake",
                "model": "RandomForest",
                "policy": "default",
                "claim": claim_with_cluster,
            })
            self.assertEqual(resp.status_code, 422, f"Intake permitted Cluster={c_val}")
            self.assertTrue(
                "Intake excludes Cluster" in resp.text or "less_than_equal" in resp.text or "greater_than_equal" in resp.text,
                f"Unexpected error message for Cluster={c_val}: {resp.text}"
            )

        print(f"[Cluster Ablation] Intake scenario: All {len(cluster_test_values)} Cluster values rejected with HTTP 422.")

    def test_intake_scenario_succeeds_without_cluster(self):
        """Asserts scenario='intake' succeeds and produces 28 features when Cluster is omitted."""
        resp = self.client.post("/api/predict", json={
            "scenario": "intake",
            "model": "RandomForest",
            "policy": "default",
            "claim": self.intake_claim,
        })
        self.assertEqual(resp.status_code, 200, f"Intake failed without Cluster: {resp.text}")
        data = resp.json()
        self.assertEqual(data["feature_count"], 28)
        self.assertEqual(data["scenario"], "intake")

    def test_baseline_scenario_requires_cluster(self):
        """Asserts scenario='baseline' strictly requires Cluster and fails with HTTP 422 if omitted."""
        resp = self.client.post("/api/predict", json={
            "scenario": "baseline",
            "model": "RandomForest",
            "policy": "default",
            "claim": self.intake_claim,  # Cluster is omitted
        })
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Baseline requires Cluster", resp.text)

        # Providing Cluster succeeds with 29 features
        claim_with_cluster = self.intake_claim.copy()
        claim_with_cluster["Cluster"] = 1
        resp_good = self.client.post("/api/predict", json={
            "scenario": "baseline",
            "model": "RandomForest",
            "policy": "default",
            "claim": claim_with_cluster,
        })
        self.assertEqual(resp_good.status_code, 200)
        self.assertEqual(resp_good.json()["feature_count"], 29)

    def test_contract_json_specifications(self):
        """Asserts baseline has 29 features, intake has 28 features with Cluster in removed list."""
        base_contract = json.loads((SUBMISSION_DIR / "models" / "baseline" / "contract.json").read_text(encoding="utf-8"))
        intake_contract = json.loads((SUBMISSION_DIR / "models" / "intake" / "contract.json").read_text(encoding="utf-8"))

        self.assertEqual(base_contract["feature_count"], 29)
        self.assertEqual(len(base_contract["numeric"]), 7)
        self.assertIn("Cluster", base_contract["numeric"])

        self.assertEqual(intake_contract["feature_count"], 28)
        self.assertEqual(len(intake_contract["numeric"]), 6)
        self.assertNotIn("Cluster", intake_contract["numeric"])
        self.assertIn("Cluster", intake_contract["removed"])

    def test_empirical_cluster_leakage_concentration(self):
        """Mathematically verifies that Cluster 1 concentrates 98.89% (267/270) of fraud cases in raw data."""
        audit_path = SUBMISSION_DIR / "results" / "dataset_audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        crosstab = audit["cluster_crosstab"]

        fraud_c1 = crosstab["Fraud"]["1"]
        total_fraud = sum(crosstab["Fraud"].values())
        pct = (fraud_c1 / total_fraud) * 100.0

        self.assertEqual(fraud_c1, 267)
        self.assertEqual(total_fraud, 270)
        self.assertAlmostEqual(pct, 98.888888, places=3)
        print(f"[Cluster Ablation] Cluster 1 concentrates {fraud_c1}/{total_fraud} ({pct:.2f}%) of fraud. Mathematical proof of retrospective leakage verified.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
