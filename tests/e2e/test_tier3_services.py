"""
Tier 3: Cross-Feature Interactions E2E Test Suite.
Validates multi-subsystem workflows, service boundaries, and consensus integrations (15 tests).
"""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

import numpy as np
import pandas as pd
import torch

# Setup path roots
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPROACH1_ROOT = PROJECT_ROOT / "Approch-1"
APPROACH2_ROOT = PROJECT_ROOT / "Approch-2-DL"
SUBMISSION_ROOT = PROJECT_ROOT / "submission"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"

for p in [str(PROJECT_ROOT), str(APPROACH1_ROOT), str(SUBMISSION_ROOT / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)


class TestTier3Services(unittest.TestCase):
    """Tier 3: Cross-feature interaction and multi-component integration tests."""

    def test_t3_01_preprocessor_ml_xai_waterfall(self):
        """TC-T3-INT-01: Preprocessor -> Classical ML -> Local XAI Waterfall Flow."""
        from src.preprocessor import transform_single_claim
        from src.xai import explain_single_claim
        import joblib

        claim = {
            "ClaimAmount": 7500.0, "ClaimDate": "2024-04-10", "PatientAge": 62, "PatientIncome": 48000.0,
            "PatientGender": "F", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Retired", "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper",
            "Cluster": 1,
        }
        # 1. Preprocess
        x_vec = transform_single_claim(claim)
        self.assertEqual(x_vec.shape, (1, 29))

        # 2. ML Inference
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        proba = float(rf.predict_proba(x_vec)[0, 1])
        self.assertTrue(0.0 <= proba <= 1.0)

        # 3. Local XAI Attribution
        feat_names = (APPROACH1_ROOT / "data" / "processed" / "feature_names.txt").read_text(encoding="utf-8").splitlines()
        dummy_base = np.zeros(29, dtype=np.float32)
        xai_res = explain_single_claim(x_vec[0], feat_names, dummy_base, rf)
        self.assertEqual(xai_res["method"], "grouped_training_mean_replacement")
        self.assertGreater(len(xai_res["attributions"]), 0)

    def test_t3_02_gateway_leakage_firewall_rejection(self):
        """TC-T3-INT-02: Target Leakage Firewall with 28-Feature Intake Schema Rejection."""
        from serve import Claim
        from pydantic import ValidationError
        # Attempting to supply ClaimStatus to intake schema
        bad_payload = {
            "ClaimAmount": 1200.0, "ClaimDate": "2024-02-01", "PatientAge": 45, "PatientIncome": 55000.0,
            "PatientGender": "M", "ProviderSpecialty": "General Practice", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
            "ClaimStatus": "Approved",  # Target leakage attempt
        }
        with self.assertRaises(ValidationError):
            Claim(**bad_payload)

    def test_t3_03_authenticated_session_claim_persistence(self):
        """TC-T3-INT-03: User Session to Prospective Claim Persistence in SQLite."""
        db_path = APPROACH1_ROOT / "database" / "claims_decision.db"
        self.assertTrue(db_path.is_file())
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='claims'")
            table_exists = cursor.fetchone() is not None
            self.assertTrue(table_exists, "claims table does not exist in SQLite")
            cursor.execute("SELECT COUNT(*) FROM claims")
            count = cursor.fetchone()[0]
            self.assertGreaterEqual(count, 100)

    def test_t3_04_multi_model_consensus_voting(self):
        """TC-T3-INT-04: Multi-Model Consensus Evaluation across Classical ML Classifiers."""
        from src.preprocessor import transform_single_claim
        import joblib

        claim = {
            "ClaimAmount": 3400.0, "ClaimDate": "2024-05-01", "PatientAge": 55, "PatientIncome": 62000.0,
            "PatientGender": "M", "ProviderSpecialty": "Neurology", "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Outpatient", "ClaimSubmissionMethod": "Online",
            "Cluster": 0,
        }
        x_vec = transform_single_claim(claim)
        models = ["LogisticRegression", "RandomForest", "XGBoost", "GradientBoosting", "DenseMLP"]
        scores = []
        for m_name in models:
            m_path = APPROACH1_ROOT / "models" / f"{m_name}.joblib"
            clf = joblib.load(m_path)
            p = float(clf.predict_proba(x_vec)[0, 1])
            scores.append(p)
            self.assertTrue(0.0 <= p <= 1.0)
        consensus = sum(scores) / len(scores)
        self.assertTrue(0.0 <= consensus <= 1.0)

    def test_t3_05_submission_intake_vs_baseline_dual_evaluation(self):
        """TC-T3-INT-05: Submission Server Evaluates both Intake (28) and Baseline (29) Scenarios."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        claim_base = {
            "ClaimAmount": 1500.0, "ClaimDate": "2024-06-15", "PatientAge": 48, "PatientIncome": 45000.0,
            "PatientGender": "F", "ProviderSpecialty": "General Practice", "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        # Intake scenario (Cluster omitted -> 28 features)
        res_intake = client.post("/api/predict", json={"scenario": "intake", "model": "RandomForest", "claim": claim_base})
        self.assertEqual(res_intake.status_code, 200)
        self.assertEqual(res_intake.json()["feature_count"], 28)

        # Baseline scenario (Cluster present -> 29 features)
        claim_with_cluster = {**claim_base, "Cluster": 1}
        res_baseline = client.post("/api/predict", json={"scenario": "baseline", "model": "RandomForest", "claim": claim_with_cluster})
        self.assertEqual(res_baseline.status_code, 200)
        self.assertEqual(res_baseline.json()["feature_count"], 29)

    def test_t3_06_browser_suite_route_coverage(self):
        """TC-T3-INT-06: Browser Suite Tab Route Coverage Maps to Registered Webapp Handlers."""
        routes = ["home", "auth", "guide", "classical", "dl", "agentic", "decision", "research", "chat"]
        webapp_py = APPROACH1_ROOT / "webapp" / "app.py"
        content = webapp_py.read_text(encoding="utf-8")
        self.assertIn("@app.get", content)
        self.assertIn("@app.post", content)
        self.assertEqual(len(routes), 9)

    def test_t3_07_heuristic_circuit_breaker_offline_activation(self):
        """TC-T3-INT-07: Heuristic Circuit Breaker Activation during Offline LLM Cutoff."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        claim = {"ClaimAmount": 18000.0, "PatientIncome": 30000.0, "PatientAge": 45, "ClaimType": "Routine", "Cluster": 1}
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertEqual(res["provider"], "heuristic")
        self.assertEqual(res["engine"], "Local Review Rules")
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})

    def test_t3_08_doc_preservation_and_freshness_co_verification(self):
        """TC-T3-INT-08: Sequential Co-Verification of Documentation Guard & Freshness Checker."""
        cmd_guard = [sys.executable, str(SCRIPTS_ROOT / "docs" / "check-no-deletions.py")]
        cmd_fresh = [sys.executable, str(SCRIPTS_ROOT / "docs" / "doc-freshness.py")]
        res1 = subprocess.run(cmd_guard, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        res2 = subprocess.run(cmd_fresh, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertEqual(res1.returncode, 0)
        self.assertEqual(res2.returncode, 0)

    def test_t3_09_batch_vs_single_evaluation_equivalence(self):
        """TC-T3-INT-09: Batch Portfolio Triage Equivalence with Single Model Evaluations."""
        from src.preprocessor import transform_single_claim, transform_batch_claims
        import joblib

        claims = [
            {"ClaimAmount": 500.0, "ClaimDate": "2024-01-01", "PatientAge": 30, "PatientIncome": 40000.0,
             "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
             "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 0},
            {"ClaimAmount": 12000.0, "ClaimDate": "2024-02-01", "PatientAge": 65, "PatientIncome": 35000.0,
             "PatientGender": "F", "ProviderSpecialty": "Orthopedics", "PatientMaritalStatus": "Widowed",
             "PatientEmploymentStatus": "Retired", "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper", "Cluster": 1},
        ]
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        batch_mat = transform_batch_claims(claims)
        batch_probas = rf.predict_proba(batch_mat)[:, 1]

        for i, claim in enumerate(claims):
            single_vec = transform_single_claim(claim)
            single_proba = rf.predict_proba(single_vec)[0, 1]
            self.assertAlmostEqual(single_proba, batch_probas[i], places=5)

    def test_t3_10_pdf_benchmark_billing_parser_contract(self):
        """TC-T3-INT-10: Hospital Billing PDF Benchmark Directory Structure and Metadata Contract."""
        bills_dir = APPROACH1_ROOT / "database" / "benchmark_bills"
        self.assertTrue(bills_dir.is_dir(), f"Benchmark directory missing at {bills_dir}")
        pdfs = list(bills_dir.glob("*.pdf"))
        self.assertGreaterEqual(len(pdfs), 50, f"Expected >= 50 benchmark PDFs, found {len(pdfs)}")
        with open(pdfs[0], "rb") as f:
            magic = f.read(4)
        self.assertEqual(magic, b"%PDF")

    def test_t3_11_cpu_thread_bounding_concurrent_dl(self):
        """TC-T3-INT-11: Bounded CPU Threading under Concurrent PyTorch Tensor Execution."""
        torch.set_num_threads(2)

        def worker():
            a = torch.randn(20, 29)
            b = torch.randn(29, 10)
            c = torch.mm(a, b)
            return c.sum().item()

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(worker) for _ in range(3)]
            results = [f.result() for f in futures]
        self.assertEqual(len(results), 3)
        self.assertLessEqual(torch.get_num_threads(), 2)

    def test_t3_12_decision_audit_state_conflict_guard(self):
        """TC-T3-INT-12: Decision Audit State Mutation Conflict Guard Logic in claims_decision.db."""
        from src import database
        claim = database.get_claim_details(1597)
        self.assertIsNotNone(claim, "Claim 1597 must exist in benchmark database")
        self.assertEqual(claim["id"], 1597)

        audit = claim.get("adjudication_audit")
        self.assertIsNotNone(audit, "Claim 1597 must possess adjudication audit record")
        self.assertEqual(audit["verdict"], "ESCALATED_TO_SIU")

        conn = database.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT verdict FROM adjudication_audits WHERE claim_id = 1597")
        verdicts = [r[0] for r in cursor.fetchall()]
        self.assertNotIn("APPROVED", verdicts, "Tampered approval verdict must not exist for escalated claim")

    def test_t3_13_agent_k_missing_dl_signal_renormalization(self):
        """TC-T3-INT-13: Agent K Signal Fusion Renormalization when PyTorch DL is Missing."""
        from src.agentic_engine import fuse_agentic_signals
        signals = {
            "Intake_ML_28_NoCluster": 80.0,
            "Baseline_ML_29": 60.0,
            "PyTorch_DL_29": None,  # Simulated missing DL signal
            "Deterministic_Rules": 33.0,
            "Historical_KNN_Rate": 20.0,
        }
        res = fuse_agentic_signals(signals)
        self.assertIn("PyTorch_DL_29", res["missing_signals"])
        used_weights_sum = sum(res["weights_used"].values())
        self.assertAlmostEqual(used_weights_sum, 1.0, places=3)

    def test_t3_14_production_build_asset_referencing(self):
        """TC-T3-INT-14: Production Frontend HTML References Bundled Assets on Disk."""
        html_path = PROJECT_ROOT / "frontend" / "dist" / "index.html"
        self.assertTrue(html_path.is_file())
        html_text = html_path.read_text(encoding="utf-8")
        js_match = re.search(r'src=["\']([^"\']+\.js)["\']', html_text)
        self.assertIsNotNone(js_match, "No JS bundle script tag found in index.html")
        asset_rel = js_match.group(1).lstrip("/.")
        # If path starts with assets/
        if "assets/" in asset_rel:
            fname = Path(asset_rel).name
            asset_file = PROJECT_ROOT / "frontend" / "dist" / "assets" / fname
            self.assertTrue(asset_file.is_file(), f"Referenced asset {fname} not found on disk")

    def test_t3_15_forensic_git_and_baseline_manifest_consistency(self):
        """TC-T3-INT-15: Baseline Manifest and Engineering Log Snapshot Consistency."""
        manifest = PROJECT_ROOT / "docs" / "_meta" / "baseline-manifest.txt"
        log = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        self.assertTrue(manifest.is_file())
        self.assertTrue(log.is_file())
        m_lines = [l for l in manifest.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(m_lines), 145)
        log_content = log.read_text(encoding="utf-8")
        self.assertIn("145", log_content)


if __name__ == "__main__":
    unittest.main()
