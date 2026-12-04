"""Target Leakage Firewall & Feature Contract Verification Suite.

Validates that:
1. Post-adjudication status (`ClaimStatus`) is completely excluded from feature vectors,
   preprocessors, and model predictions across all platform tiers (invariance property).
2. Surrogate identifiers (`ClaimID`, `PatientID`, `ProviderID`, `DiagnosisCode`,
   `ProcedureCode`, `ProviderLocation`) are strictly stripped or forbidden before tensorization.
3. Feature contracts adhere to 29-feature baseline and 28-feature intake ablation specs,
   with zero occurrences of forbidden columns.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import unittest
import uuid
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
import torch

# Paths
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

from src.config import (  # type: ignore  # from Approch-1
    CATEGORICAL_CATEGORIES,
    CATEGORICAL_FEATURES,
    DROP_COLUMNS,
    HIGH_CARDINALITY_COLUMNS,
    ID_COLUMNS,
    INDIA_METADATA_COLUMNS,
    INTAKE_NUMERIC_FEATURES,
    LEAKY_COLUMNS,
    NUMERIC_FEATURES,
    PROCESSED_DATA_DIR,
)
from src.preprocessor import clean_and_prepare_features, transform_batch_claims, transform_single_claim  # type: ignore

import common  # from submission/scripts
import serve  # from submission/scripts
from app.schemas.claims import ClaimInput  # from ml-service
from app.services.classical_service import _frame_from_claim, predict_classical  # from ml-service
from app.services.dl_service import predict_dl  # from ml-service

import dl_common  # from Approch-2-DL/scripts
import dl_advanced_models  # from Approch-2-DL/scripts
import submission_models  # from Approch-2-DL/scripts


def _get_approach3_predict_helpers():
    """Dynamically load Approach-3-Agentic-AI prediction helpers avoiding namespace clash."""
    # Save any loaded ml-service app modules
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
        # Restore ml-service app
        sys.path.remove(str(APPROACH3_DIR))
        for k in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
            del sys.modules[k]
        sys.modules.update(app_mods)
    return ClaimInput_a3, eval_rules, pred_fraud


class TargetLeakageFirewallTestCase(unittest.TestCase):
    """Rigorous unit test suite verifying zero target leakage and contract adherence."""

    @classmethod
    def setUpClass(cls):
        # Set CPU thread limit to ensure deterministic CPU execution
        torch.set_num_threads(2)
        os.environ["OMP_NUM_THREADS"] = "2"

        # Canonical baseline claim dictionary
        cls.base_claim: Dict[str, Any] = {
            "ClaimAmount": 5000.0,
            "ClaimDate": "2024-01-15",
            "PatientAge": 45,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientIncome": 65000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Inpatient",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
        }

        # Canonical intake claim dictionary (Cluster omitted)
        cls.intake_claim: Dict[str, Any] = {
            "ClaimAmount": 5000.0,
            "ClaimDate": "2024-01-15",
            "PatientAge": 45,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientIncome": 65000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Inpatient",
            "ClaimSubmissionMethod": "Online",
        }

    # =========================================================================
    # 1. test_claim_status_invariance
    # =========================================================================

    def test_india_metadata_is_excluded_from_vectors(self):
        clean = transform_single_claim(self.base_claim)
        for field in INDIA_METADATA_COLUMNS:
            for value in ('SYNTHETIC-ONLY', {'nested': 'SYNTHETIC-ONLY'}, None):
                changed = {**self.base_claim, field: value}
                np.testing.assert_array_equal(clean, transform_single_claim(changed))
        self.assertTrue(set(INDIA_METADATA_COLUMNS).issubset(DROP_COLUMNS))

    def test_claim_status_invariance_preprocessor_single(self):
        """Verifies transform_single_claim is mathematically invariant to ClaimStatus values."""
        v_base = transform_single_claim(self.base_claim)
        self.assertEqual(v_base.shape, (1, 29), "Baseline vector must be (1, 29)")
        self.assertEqual(v_base.dtype, np.float32, "Baseline vector must be float32")

        status_variations = ["Approved", "Denied", "Pending", "Under_Review", None, ""]
        for status in status_variations:
            with self.subTest(status=status):
                claim_variant = self.base_claim.copy()
                if status is not None:
                    claim_variant["ClaimStatus"] = status
                v_variant = transform_single_claim(claim_variant)
                diff = np.max(np.abs(v_base - v_variant))
                self.assertEqual(diff, 0.0, f"ClaimStatus='{status}' caused vector divergence (diff={diff})")

    def test_claim_status_invariance_preprocessor_batch(self):
        """Verifies transform_batch_claims produces identical vectors regardless of ClaimStatus."""
        batch_clean = [self.base_claim.copy(), self.base_claim.copy()]
        batch_leaky = [
            {**self.base_claim, "ClaimStatus": "Approved"},
            {**self.base_claim, "ClaimStatus": "Denied"},
        ]

        m_clean = transform_batch_claims(batch_clean)
        m_leaky = transform_batch_claims(batch_leaky)
        self.assertEqual(m_clean.shape, (2, 29))
        self.assertEqual(m_leaky.shape, (2, 29))
        np.testing.assert_array_equal(m_clean, m_leaky, "Batch preprocessor diverged on ClaimStatus")

    def test_claim_status_invariance_approch1_models(self):
        """Verifies all 6 Approch-1 classical ML models yield identical scores across ClaimStatus."""
        models_dir = APPROACH1_DIR / "models"
        model_names = ["DenseMLP", "GradientBoosting", "LogisticRegression", "RandomForest", "SVM", "XGBoost"]

        v_clean = transform_single_claim(self.base_claim)
        v_approved = transform_single_claim({**self.base_claim, "ClaimStatus": "Approved"})
        v_denied = transform_single_claim({**self.base_claim, "ClaimStatus": "Denied"})

        for name in model_names:
            model_path = models_dir / f"{name}.joblib"
            self.assertTrue(model_path.exists(), f"Missing model checkpoint: {model_path}")
            model = joblib.load(model_path)

            def get_score(v):
                if hasattr(model, "predict_proba"):
                    return float(model.predict_proba(v)[:, 1][0])
                return float(model.decision_function(v)[0])

            score_clean = get_score(v_clean)
            score_appr = get_score(v_approved)
            score_den = get_score(v_denied)

            self.assertAlmostEqual(score_clean, score_appr, places=7, msg=f"{name} score changed with ClaimStatus='Approved'")
            self.assertAlmostEqual(score_clean, score_den, places=7, msg=f"{name} score changed with ClaimStatus='Denied'")

    def test_claim_status_invariance_approch2_dl_models(self):
        """Verifies all 5 Approch-2-DL PyTorch models yield identical predictions across ClaimStatus."""
        v_clean = transform_single_claim(self.base_claim)
        v_denied = transform_single_claim({**self.base_claim, "ClaimStatus": "Denied"})
        t_clean = torch.tensor(v_clean, dtype=torch.float32)
        t_denied = torch.tensor(v_denied, dtype=torch.float32)

        # 1. Supervised models (MLP, ResidualMLP, CNN1D)
        for name, cls in [
            ("mlp/mlp_best.pt", dl_common.MLP),
            ("residualmlp/residualmlp_best.pt", submission_models.ResidualMLP),
            ("cnn1d/cnn1d_best.pt", submission_models.CNN1D),
        ]:
            ckpt_path = APPROACH2_DIR / "models" / name
            ckpt = torch.load(ckpt_path, map_location="cpu")
            state = ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt.get("state_dict", ckpt)
            model = cls(input_dim=29)
            model.load_state_dict(state)
            model.eval()

            with torch.inference_mode():
                out_clean = torch.sigmoid(model(t_clean)).item()
                out_denied = torch.sigmoid(model(t_denied)).item()
            self.assertAlmostEqual(out_clean, out_denied, places=7, msg=f"Approch-2 {name} diverged")

        # 2. TabTransformer
        tt_path = APPROACH2_DIR / "models" / "tabtransformer" / "tabtransformer_best.pt"
        tt_ckpt = torch.load(tt_path, map_location="cpu")
        tt_state = tt_ckpt["model_state_dict"] if "model_state_dict" in tt_ckpt else tt_ckpt.get("state_dict", tt_ckpt)
        tt_model = dl_advanced_models.TabTransformer(input_dim=29)
        tt_model.load_state_dict(tt_state)
        tt_model.eval()
        with torch.inference_mode():
            tt_clean = torch.sigmoid(tt_model(t_clean)).item()
            tt_denied = torch.sigmoid(tt_model(t_denied)).item()
        self.assertAlmostEqual(tt_clean, tt_denied, places=7, msg="TabTransformer diverged")

        # 3. Autoencoder
        ae_path = APPROACH2_DIR / "models" / "autoencoder" / "autoencoder_best.pt"
        ae_ckpt = torch.load(ae_path, map_location="cpu")
        ae_state = ae_ckpt["model_state_dict"] if "model_state_dict" in ae_ckpt else ae_ckpt.get("state_dict", ae_ckpt)
        ae_model = dl_advanced_models.Autoencoder(input_dim=29)
        ae_model.load_state_dict(ae_state)
        ae_model.eval()
        with torch.inference_mode():
            rec_clean = torch.mean((t_clean - ae_model(t_clean)) ** 2).item()
            rec_denied = torch.mean((t_denied - ae_model(t_denied)) ** 2).item()
        self.assertAlmostEqual(rec_clean, rec_denied, places=7, msg="Autoencoder diverged")

    def test_claim_status_invariance_submission_models(self):
        """Verifies submission baseline & intake models are invariant to ClaimStatus."""
        for scenario in ["baseline", "intake"]:
            prep = joblib.load(SUBMISSION_DIR / "models" / scenario / "preprocessor.joblib")
            claim = self.base_claim if scenario == "baseline" else self.intake_claim
            leaky_claim = claim.copy()
            leaky_claim["ClaimStatus"] = "Denied"

            df_clean = common.frame(pd.DataFrame([claim]))
            df_leaky = common.frame(pd.DataFrame([leaky_claim]))

            x_clean = prep.transform(df_clean).astype("float32")
            x_leaky = prep.transform(df_leaky).astype("float32")
            np.testing.assert_array_equal(x_clean, x_leaky)

            for name in common.CLASSICAL + common.NEURAL:
                m = common.load_model(scenario, name)
                s_clean = float(common.scores(m, x_clean, name in common.NEURAL)[0])
                s_leaky = float(common.scores(m, x_leaky, name in common.NEURAL)[0])
                self.assertAlmostEqual(s_clean, s_leaky, places=7, msg=f"Submission {scenario}/{name} diverged")

    def test_claim_status_invariance_ml_service(self):
        """Verifies ml-service classical and DL predictions are invariant to ClaimStatus."""
        claim_clean = ClaimInput(**self.base_claim)
        claim_leaky = ClaimInput(**{**self.base_claim, "ClaimStatus": "Denied"})

        f_clean = _frame_from_claim(claim_clean)
        f_leaky = _frame_from_claim(claim_leaky)
        pd.testing.assert_frame_equal(f_clean, f_leaky)

        res_rf_clean = predict_classical(claim_clean, "RandomForest")
        res_rf_leaky = predict_classical(claim_leaky, "RandomForest")
        self.assertEqual(res_rf_clean.fraud_score, res_rf_leaky.fraud_score)

        res_mlp_clean = predict_dl(claim_clean, "MLP")
        res_mlp_leaky = predict_dl(claim_leaky, "MLP")
        self.assertEqual(res_mlp_clean.fraud_score, res_mlp_leaky.fraud_score)

    def test_claim_status_invariance_approach3_agentic(self):
        """Verifies Approach-3 clinical rules and fraud prediction are invariant to ClaimStatus."""
        ClaimInput_a3, eval_rules, pred_fraud = _get_approach3_predict_helpers()

        inp_clean = ClaimInput_a3(**self.base_claim)
        inp_leaky = ClaimInput_a3(**{**self.base_claim, "ClaimStatus": "Approved"})

        rules_score_clean, findings_clean = eval_rules(inp_clean)
        rules_score_leaky, findings_leaky = eval_rules(inp_leaky)
        self.assertEqual(rules_score_clean, rules_score_leaky)
        self.assertEqual(findings_clean, findings_leaky)

        resp_clean = asyncio.run(pred_fraud(inp_clean))
        resp_leaky = asyncio.run(pred_fraud(inp_leaky))
        self.assertEqual(resp_clean.fraud_score, resp_leaky.fraud_score)
        self.assertEqual(resp_clean.prediction, resp_leaky.prediction)

    # =========================================================================
    # 2. test_surrogate_id_stripping
    # =========================================================================

    def test_surrogate_id_stripping_preprocessor(self):
        """Verifies surrogate identifiers and high-cardinality codes are stripped by preprocessor."""
        v_clean = transform_single_claim(self.base_claim)

        # Inject random surrogate IDs and high-cardinality codes
        claim_with_surrogates = self.base_claim.copy()
        claim_with_surrogates.update({
            "ClaimID": f"CLM-{uuid.uuid4().hex[:8]}",
            "PatientID": f"PAT-{uuid.uuid4().hex[:8]}",
            "ProviderID": f"PRV-{uuid.uuid4().hex[:8]}",
            "DiagnosisCode": "D9999",
            "ProcedureCode": "P8888",
            "ProviderLocation": "LOC-RANDOM",
            "ClaimLegitimacy": "Fraud",
        })

        v_with_ids = transform_single_claim(claim_with_surrogates)
        np.testing.assert_array_equal(v_clean, v_with_ids, "Surrogate IDs leaked into feature vector")

    def test_surrogate_id_exclusion_in_feature_names(self):
        """Verifies frozen feature names files contain zero occurrences of forbidden columns."""
        forbidden_tokens = set(ID_COLUMNS + HIGH_CARDINALITY_COLUMNS + LEAKY_COLUMNS + ["ClaimLegitimacy"])

        feature_files = [
            APPROACH1_DIR / "data" / "processed" / "feature_names.txt",
            APPROACH2_DIR / "results" / "processed" / "feature_names.txt",
        ]

        for ff in feature_files:
            self.assertTrue(ff.exists(), f"Missing feature names file: {ff}")
            names = [line.strip() for line in ff.read_text(encoding="utf-8").splitlines() if line.strip()]
            for name in names:
                for forbidden in forbidden_tokens:
                    self.assertNotIn(
                        forbidden.lower(),
                        name.lower(),
                        f"Forbidden leakage token '{forbidden}' found in {ff}: {name}",
                    )

    def test_surrogate_id_forbidden_in_serve_schema(self):
        """Verifies submission serve.py schema rejects any forbidden surrogate identifiers."""
        from pydantic import ValidationError

        forbidden_keys = [
            "ClaimStatus",
            "ClaimID",
            "PatientID",
            "ProviderID",
            "DiagnosisCode",
            "ProcedureCode",
            "ProviderLocation",
            "ClaimLegitimacy",
        ]

        for k in forbidden_keys:
            bad_dict = self.base_claim.copy()
            bad_dict[k] = "LEAK_PROBE"
            with self.subTest(forbidden_key=k):
                with self.assertRaises(ValidationError, msg=f"serve.Claim permitted forbidden key: {k}"):
                    serve.Claim(**bad_dict)

    def test_surrogate_id_stripping_in_ml_service(self):
        """Verifies ml-service strips surrogate metadata and reports them in excluded_input_fields."""
        claim_with_meta = ClaimInput(
            **self.base_claim,
            ClaimID="CLM-TEST-001",
            PatientID="PAT-TEST-002",
            ProviderID="PRV-TEST-003",
            DiagnosisCode="D123",
            ProcedureCode="P456",
            ProviderLocation="NY",
        )
        f = _frame_from_claim(claim_with_meta)
        for col in ["ClaimID", "PatientID", "ProviderID", "DiagnosisCode", "ProcedureCode", "ProviderLocation"]:
            self.assertNotIn(col, f.columns, f"{col} was not stripped from frame")

        pred_resp = predict_classical(claim_with_meta, "RandomForest")
        for excluded in ["ClaimID", "PatientID", "ProviderID", "DiagnosisCode", "ProcedureCode", "ProviderLocation"]:
            self.assertIn(excluded, pred_resp.excluded_input_fields)

    # =========================================================================
    # 3. test_preprocessor_column_contract
    # =========================================================================

    def test_baseline_contract_29_features(self):
        """Verifies baseline feature contract adheres to exactly 29 dimensions (7 num + 22 cat)."""
        self.assertEqual(len(NUMERIC_FEATURES), 7, "Baseline numeric features must be 7")
        self.assertIn("Cluster", NUMERIC_FEATURES, "Baseline must include Cluster")

        expected_cat_indicators = sum(len(v) for v in CATEGORICAL_CATEGORIES.values())
        self.assertEqual(expected_cat_indicators, 22, "Baseline categorical indicators must be 22")
        self.assertEqual(len(NUMERIC_FEATURES) + expected_cat_indicators, 29)

        # Check baseline contract.json in submission
        contract_path = SUBMISSION_DIR / "models" / "baseline" / "contract.json"
        self.assertTrue(contract_path.exists())
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        self.assertEqual(contract["feature_count"], 29)
        self.assertEqual(len(contract["numeric"]), 7)
        self.assertEqual(len(contract["categorical"]), 6)
        self.assertEqual(len(contract["features"]), 29)
        self.assertIn("Cluster", contract["numeric"])

    def test_intake_contract_28_features(self):
        """Verifies intake ablation feature contract adheres to exactly 28 dimensions (Cluster removed)."""
        self.assertEqual(len(INTAKE_NUMERIC_FEATURES), 6, "Intake numeric features must be 6")
        self.assertNotIn("Cluster", INTAKE_NUMERIC_FEATURES, "Intake must NOT include Cluster")

        expected_cat_indicators = sum(len(v) for v in CATEGORICAL_CATEGORIES.values())
        self.assertEqual(len(INTAKE_NUMERIC_FEATURES) + expected_cat_indicators, 28)

        # Check intake contract.json in submission
        contract_path = SUBMISSION_DIR / "models" / "intake" / "contract.json"
        self.assertTrue(contract_path.exists())
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        self.assertEqual(contract["feature_count"], 28)
        self.assertEqual(len(contract["numeric"]), 6)
        self.assertEqual(len(contract["categorical"]), 6)
        self.assertEqual(len(contract["features"]), 28)
        self.assertNotIn("Cluster", contract["numeric"])
        self.assertIn("Cluster", contract["removed"], "Cluster must be documented in removed list")

    def test_retrospective_cluster_leakage_justification(self):
        """Verifies empirical justification for Cluster ablation: Cluster 1 concentrates ~98.89% of fraud."""
        audit_path = SUBMISSION_DIR / "results" / "dataset_audit.json"
        self.assertTrue(audit_path.exists(), "Missing dataset_audit.json")
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        crosstab = audit["cluster_crosstab"]

        fraud_c1 = crosstab["Fraud"]["1"]
        total_fraud = sum(crosstab["Fraud"].values())
        fraud_ratio = fraud_c1 / total_fraud

        self.assertEqual(fraud_c1, 267)
        self.assertEqual(total_fraud, 270)
        self.assertAlmostEqual(fraud_ratio, 267 / 270, places=4)
        self.assertGreater(fraud_ratio, 0.98, "Cluster 1 must concentrate >98% of fraud to justify ablation")

    def test_scenario_cluster_routing_in_serve(self):
        """Verifies serve.py strictly enforces scenario separation: baseline requires Cluster, intake forbids Cluster."""
        from fastapi.testclient import TestClient
        client = TestClient(serve.app)

        # Baseline request without Cluster -> 422
        claim_no_cluster = self.intake_claim.copy()
        resp_base_bad = client.post("/api/predict", json={
            "scenario": "baseline",
            "model": "RandomForest",
            "policy": "default",
            "claim": claim_no_cluster,
        })
        self.assertEqual(resp_base_bad.status_code, 422)
        self.assertIn("Baseline requires Cluster", resp_base_bad.text)

        # Intake request with Cluster -> 422
        claim_with_cluster = self.base_claim.copy()
        resp_intake_bad = client.post("/api/predict", json={
            "scenario": "intake",
            "model": "RandomForest",
            "policy": "default",
            "claim": claim_with_cluster,
        })
        self.assertEqual(resp_intake_bad.status_code, 422)
        self.assertIn("Intake excludes Cluster", resp_intake_bad.text)


if __name__ == "__main__":
    unittest.main()
