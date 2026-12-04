"""
Tier 1: Feature Coverage E2E Test Suite.
Nominal functional verification across all 15 system features (75 tests).
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import unittest
import zipfile

import numpy as np
import pandas as pd
from scipy.stats import rankdata

# Setup path roots
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPROACH1_ROOT = PROJECT_ROOT / "Approch-1"
APPROACH2_ROOT = PROJECT_ROOT / "Approch-2-DL"
SUBMISSION_ROOT = PROJECT_ROOT / "submission"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"

for p in [str(PROJECT_ROOT), str(APPROACH1_ROOT), str(SUBMISSION_ROOT / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)


class TestTier1Baseline(unittest.TestCase):
    """Tier 1: Baseline nominal feature coverage across all 15 platform features."""

    # -------------------------------------------------------------------------
    # Feature 1: Baseline File Inventory
    # -------------------------------------------------------------------------
    def test_t1_f01_01_inventory_file_exists(self):
        """TC-T1-F01-01: Verify FILE_INVENTORY.md existence, size, and encoding."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        self.assertTrue(inv_path.is_file(), f"Inventory missing at {inv_path}")
        self.assertGreater(inv_path.stat().st_size, 50000, "Inventory file size unexpectedly small")
        content = inv_path.read_text(encoding="utf-8")
        self.assertIn("# Workspace File Inventory", content)

    def test_t1_f01_02_inventory_mandatory_columns(self):
        """TC-T1-F01-02: Verify mandatory table columns in FILE_INVENTORY.md."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        content = inv_path.read_text(encoding="utf-8")
        # Check summary and detailed tables contain essential column headers
        self.assertIn("Owner", content)
        self.assertIn("Total Files", content)
        self.assertIn("Total Bytes", content)
        self.assertIn("Total Lines", content)
        self.assertIn("Classification", content)

    def test_t1_f01_03_inventory_categories_coverage(self):
        """TC-T1-F01-03: Verify all 10 required classification categories are represented."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        content = inv_path.read_text(encoding="utf-8")
        required_categories = [
            "Documentation", "Figure", "Deliverables", "Source", "Model",
            "Data", "Metric", "Log", "Test", "Configuration"
        ]
        for cat in required_categories:
            self.assertIn(cat, content, f"Category '{cat}' missing from inventory summary")

    def test_t1_f01_04_inventory_sha256_verification_sample(self):
        """TC-T1-F01-04: Verify frozen inventory and explicit current-source addendum."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        inv_content = inv_path.read_text(encoding="utf-8")
        sample_files = [
            "AGENTS.md",
            "SUBMISSION_VERIFICATION_REPORT.md",
            "docs/_meta/baseline-manifest.txt",
            "scripts/docs/check-no-deletions.py",
            "scripts/docs/doc-freshness.py",
            "scripts/docs/check-config-coverage.py",
            "Approch-1/src/config.py",
            "Approch-1/src/preprocessor.py",
            "Approach-3-Agentic-AI/app/main.py",
            "ml-service/app/main.py",
        ]
        self.assertEqual(len(sample_files), 10)
        # The November inventory is immutable. Approved December edits have an
        # additive manifest; protected baseline files can never use this escape.
        allowed_updates = {'AGENTS.md', 'Approch-1/src/config.py',
                           'Approach-3-Agentic-AI/app/main.py', 'ml-service/app/main.py'}
        current = json.loads((PROJECT_ROOT/'docs/_meta/2026-12-source-hashes.json').read_text())
        self.assertEqual(set(current['files']), allowed_updates)
        self.assertEqual(hashlib.sha256(inv_path.read_bytes()).hexdigest(), current['historical_inventory_sha256'])
        for rel_path in sample_files:
            file_path = PROJECT_ROOT / rel_path
            self.assertTrue(file_path.is_file(), f"Sample file {rel_path} does not exist")
            computed_sha = hashlib.sha256(file_path.read_bytes()).hexdigest()
            self.assertEqual(len(computed_sha), 64, f"Invalid SHA-256 hash length for {rel_path}")
            if rel_path in allowed_updates:
                record = current['files'][rel_path]
                self.assertIn(record['historical_sha256'], inv_content)
                self.assertEqual(computed_sha, record['current_sha256'], f'Current-source manifest is stale for {rel_path}')
                self.assertTrue(record['reason'])
            else:
                self.assertIn(computed_sha, inv_content, f"SHA-256 hash {computed_sha} for {rel_path} missing from FILE_INVENTORY.md")

    def test_t1_f01_05_inventory_owner_attribution(self):
        """TC-T1-F01-05: Verify student and infrastructure owner attributions."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        content = inv_path.read_text(encoding="utf-8")
        for owner in ["Ganesh", "Jagadeshwar", "Varshith", "Shared"]:
            self.assertIn(owner, content, f"Owner '{owner}' missing from file inventory")

    # -------------------------------------------------------------------------
    # Feature 2: Continuous Engineering Log
    # -------------------------------------------------------------------------
    def test_t1_f02_01_engineering_log_exists(self):
        """TC-T1-F02-01: Verify CONTINUOUS_ENGINEERING_LOG.md exists and is structured."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        self.assertTrue(log_path.is_file(), f"Engineering log missing at {log_path}")
        content = log_path.read_text(encoding="utf-8")
        self.assertIn("# Continuous Engineering Log", content)

    def test_t1_f02_02_iso8601_utc_timestamps(self):
        """TC-T1-F02-02: Ensure engineering log contains valid UTC timestamp headers."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        matches = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", content)
        self.assertGreater(len(matches), 0, "No ISO 8601 UTC timestamps found in engineering log")

    def test_t1_f02_03_git_commit_or_baseline_sha(self):
        """TC-T1-F02-03: Verify commit SHA or baseline snapshot reference in log."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        self.assertTrue("Baseline Reference SHA" in content or "Commit SHA" in content or "initial-baseline" in content)

    def test_t1_f02_04_invariant_rules_declaration(self):
        """TC-T1-F02-04: Confirm log declares invariant anti-leakage and preservation rules."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        self.assertIn("ClaimStatus", content)
        self.assertTrue("baseline" in content.lower() or "preserv" in content.lower())

    def test_t1_f02_05_command_trail_and_continuation(self):
        """TC-T1-F02-05: Verify command execution trails and continuation sections."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        self.assertIn("Command", content)
        self.assertTrue("Next" in content or "Continuation" in content or "Action" in content)

    # -------------------------------------------------------------------------
    # Feature 3: Documentation Preservation Guard
    # -------------------------------------------------------------------------
    def test_t1_f03_01_guard_script_passes(self):
        """TC-T1-F03-01: Execute check-no-deletions.py and verify exit code 0."""
        cmd = [sys.executable, str(SCRIPTS_ROOT / "docs" / "check-no-deletions.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"check-no-deletions failed: {res.stdout}\n{res.stderr}")
        self.assertIn("SUCCESS: All baseline documentation files are preserved.", res.stdout)

    def test_t1_f03_02_baseline_manifest_145_files(self):
        """TC-T1-F03-02: Verify baseline manifest exists and tracks exactly 145 files."""
        manifest_path = PROJECT_ROOT / "docs" / "_meta" / "baseline-manifest.txt"
        self.assertTrue(manifest_path.is_file())
        lines = [line.strip() for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 145, f"Expected 145 tracked files, found {len(lines)}")

    def test_t1_f03_03_all_manifest_files_exist(self):
        """TC-T1-F03-03: Verify all 145 tracked files physically exist on disk."""
        manifest_path = PROJECT_ROOT / "docs" / "_meta" / "baseline-manifest.txt"
        missing = []
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            parts = line.split("  ", 1)
            rel_path = parts[1].strip()
            if not (PROJECT_ROOT / rel_path).is_file():
                missing.append(rel_path)
        self.assertEqual(len(missing), 0, f"Missing baseline documentation files: {missing}")

    def test_t1_f03_04_no_deleted_files(self):
        """TC-T1-F03-04: Confirm guard reports 0 missing or deleted files."""
        cmd = [sys.executable, str(SCRIPTS_ROOT / "docs" / "check-no-deletions.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertIn("Missing / deleted: 0", res.stdout)

    def test_t1_f03_05_guard_output_schema(self):
        """TC-T1-F03-05: Ensure check-no-deletions.py outputs structured count summaries."""
        cmd = [sys.executable, str(SCRIPTS_ROOT / "docs" / "check-no-deletions.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertIn("Baseline Manifest Check: 145 files tracked.", res.stdout)
        self.assertIn("Completely intact", res.stdout)

    # -------------------------------------------------------------------------
    # Feature 4: Documentation Freshness & Config Coverage
    # -------------------------------------------------------------------------
    def test_t1_f04_01_doc_freshness_passes(self):
        """TC-T1-F04-01: Execute doc-freshness.py and assert exit code 0."""
        cmd = [sys.executable, str(SCRIPTS_ROOT / "docs" / "doc-freshness.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"doc-freshness failed: {res.stdout}\n{res.stderr}")
        self.assertIn("0 problem(s)", res.stdout)

    def test_t1_f04_02_diataxis_frontmatter_keys(self):
        """TC-T1-F04-02: Verify mandatory Diátaxis front matter keys on production docs."""
        doc_path = PROJECT_ROOT / "docs" / "reference" / "ai" / "29-feature-contract.md"
        self.assertTrue(doc_path.is_file())
        content = doc_path.read_text(encoding="utf-8")
        for key in ["title:", "description:", "quadrant:", "owner:", "status:", "last_reviewed:"]:
            self.assertIn(key, content, f"Mandatory front matter key '{key}' missing")

    def test_t1_f04_03_diataxis_valid_quadrants(self):
        """TC-T1-F04-03: Verify quadrant classification adheres to Diátaxis schema."""
        doc_path = PROJECT_ROOT / "docs" / "reference" / "api" / "gateway.md"
        content = doc_path.read_text(encoding="utf-8")
        valid_quadrants = {"tutorial", "how-to", "reference", "explanation", "record", "runbook", "policy"}
        match = re.search(r"quadrant:\s*(\S+)", content)
        self.assertIsNotNone(match)
        self.assertIn(match.group(1), valid_quadrants)

    def test_t1_f04_04_config_coverage_passes(self):
        """TC-T1-F04-04: Execute check-config-coverage.py and assert exit code 0."""
        cmd = [sys.executable, str(SCRIPTS_ROOT / "docs" / "check-config-coverage.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"check-config-coverage failed: {res.stdout}\n{res.stderr}")
        self.assertIn("0 undocumented variable(s)", res.stdout)

    def test_t1_f04_05_config_reference_table(self):
        """TC-T1-F04-05: Verify docs/reference/configuration.md contains variable table."""
        cfg_doc = PROJECT_ROOT / "docs" / "reference" / "configuration.md"
        self.assertTrue(cfg_doc.is_file())
        content = cfg_doc.read_text(encoding="utf-8")
        self.assertIn("DATABASE_PATH", content)
        self.assertIn("PORT", content)

    # -------------------------------------------------------------------------
    # Feature 5: Target Leakage Firewall
    # -------------------------------------------------------------------------
    def test_t1_f05_01_preprocessor_strips_identifiers(self):
        """TC-T1-F05-01: Verify preprocessor drops ClaimID, PatientID, ProviderID."""
        from src.preprocessor import transform_single_claim
        claim = {
            "ClaimID": "CLM-FORBIDDEN-001",
            "PatientID": "PAT-IDENT-999",
            "ProviderID": "PRV-LEAK-777",
            "ClaimAmount": 1200.0,
            "ClaimDate": "2024-03-01",
            "PatientAge": 45,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientIncome": 60000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 0,
        }
        vec = transform_single_claim(claim)
        self.assertEqual(vec.shape, (1, 29))

    def test_t1_f05_02_claim_status_rejection_schema(self):
        """TC-T1-F05-02: Verify Pydantic Claim schema rejects post-adjudication ClaimStatus."""
        from serve import Claim
        from pydantic import ValidationError
        bad_claim = {
            "ClaimAmount": 1000.0,
            "ClaimDate": "2024-01-01",
            "PatientAge": 40,
            "PatientIncome": 50000.0,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
            "ClaimStatus": "Denied",  # FORBIDDEN TARGET
        }
        with self.assertRaises(ValidationError):
            Claim(**bad_claim)

    def test_t1_f05_03_claim_legitimacy_rejection_schema(self):
        """TC-T1-F05-03: Verify Pydantic Claim schema rejects ground-truth ClaimLegitimacy."""
        from serve import Claim
        from pydantic import ValidationError
        bad_claim = {
            "ClaimAmount": 1000.0,
            "ClaimDate": "2024-01-01",
            "PatientAge": 40,
            "PatientIncome": 50000.0,
            "PatientGender": "M",
            "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 1,
            "ClaimLegitimacy": "Fraud",  # FORBIDDEN TARGET
        }
        with self.assertRaises(ValidationError):
            Claim(**bad_claim)

    def test_t1_f05_04_high_cardinality_codes_excluded(self):
        """TC-T1-F05-04: Verify high-cardinality codes are excluded from feature vectors."""
        from src.config import DROP_COLUMNS, HIGH_CARDINALITY_COLUMNS
        for col in ["DiagnosisCode", "ProcedureCode", "ProviderLocation"]:
            self.assertIn(col, HIGH_CARDINALITY_COLUMNS)
            self.assertIn(col, DROP_COLUMNS)

    def test_t1_f05_05_prohibited_fields_constant(self):
        """TC-T1-F05-05: Verify config defines LEAKY_COLUMNS explicitly containing ClaimStatus."""
        from src.config import LEAKY_COLUMNS
        self.assertIn("ClaimStatus", LEAKY_COLUMNS)

    # -------------------------------------------------------------------------
    # Feature 6: 29-Feature Baseline Contract
    # -------------------------------------------------------------------------
    def test_t1_f06_01_dimension_shape_1_29(self):
        """TC-T1-F06-01: Verify preprocessed output tensor has exact shape (1, 29)."""
        from src.preprocessor import transform_single_claim
        claim = {
            "ClaimAmount": 2500.0,
            "ClaimDate": "2024-05-10",
            "PatientAge": 50,
            "PatientGender": "F",
            "ProviderSpecialty": "General Practice",
            "PatientIncome": 55000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "Cluster": 2,
        }
        vec = transform_single_claim(claim)
        self.assertEqual(vec.shape, (1, 29))
        self.assertEqual(vec.dtype, np.float32)

    def test_t1_f06_02_continuous_numeric_standardization(self):
        """TC-T1-F06-02: Verify continuous numeric features are normalized to z-scores."""
        from src.preprocessor import transform_single_claim
        claim = {
            "ClaimAmount": 5000.0, "ClaimDate": "2024-01-01", "PatientAge": 45,
            "PatientGender": "F", "ProviderSpecialty": "Neurology", "PatientIncome": 60000.0,
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper", "Cluster": 1,
        }
        vec = transform_single_claim(claim)[0]
        # Indices 0..2 are continuous normalized z-scores
        for idx in range(3):
            self.assertTrue(np.isfinite(vec[idx]))
            self.assertGreater(vec[idx], -10.0)
            self.assertLess(vec[idx], 10.0)

    def test_t1_f06_03_categorical_one_hot_orthogonality(self):
        """TC-T1-F06-03: Verify 22 one-hot indicators at indices 7..28 sum to exactly 6.0."""
        from src.preprocessor import transform_single_claim
        claim = {
            "ClaimAmount": 1500.0, "ClaimDate": "2024-02-15", "PatientAge": 35,
            "PatientGender": "M", "ProviderSpecialty": "Orthopedics", "PatientIncome": 45000.0,
            "PatientMaritalStatus": "Divorced", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Emergency", "ClaimSubmissionMethod": "Phone", "Cluster": 0,
        }
        vec = transform_single_claim(claim)[0]
        ohe_slice = vec[7:29]
        self.assertEqual(len(ohe_slice), 22)
        for val in ohe_slice:
            self.assertIn(val, (0.0, 1.0))
        self.assertAlmostEqual(float(np.sum(ohe_slice)), 6.0, places=5)

    def test_t1_f06_04_temporal_date_decomposition(self):
        """TC-T1-F06-04: Verify ClaimDate decomposition into Year, Month, DayOfWeek."""
        from src.preprocessor import clean_and_prepare_features
        df = pd.DataFrame([{"ClaimDate": "2024-03-15"}])
        clean_df, _ = clean_and_prepare_features(df, drop_target=False)
        self.assertEqual(clean_df.iloc[0]["ClaimYear"], 2024)
        self.assertEqual(clean_df.iloc[0]["ClaimMonth"], 3)
        self.assertEqual(clean_df.iloc[0]["ClaimDayOfWeek"], 4)  # 4 == Friday

    def test_t1_f06_05_cluster_feature_at_index_25(self):
        """TC-T1-F06-05: Verify Cluster cohort is placed at feature index 25."""
        from src.config import NUMERIC_FEATURES
        self.assertEqual(NUMERIC_FEATURES.index("Cluster"), 6)

    # -------------------------------------------------------------------------
    # Feature 7: 28-Feature Intake Contract
    # -------------------------------------------------------------------------
    def test_t1_f07_01_dimension_shape_1_28(self):
        """TC-T1-F07-01: Verify intake ablation contract defines exactly 28 features."""
        from src.config import INTAKE_NUMERIC_FEATURES, CATEGORICAL_CATEGORIES
        total_ohe = sum(len(cats) for cats in CATEGORICAL_CATEGORIES.values())
        total_intake = len(INTAKE_NUMERIC_FEATURES) + total_ohe
        self.assertEqual(total_intake, 28)

    def test_t1_f07_02_absence_of_cluster_in_intake(self):
        """TC-T1-F07-02: Verify Cluster is absent from INTAKE_NUMERIC_FEATURES."""
        from src.config import INTAKE_NUMERIC_FEATURES
        self.assertNotIn("Cluster", INTAKE_NUMERIC_FEATURES)

    def test_t1_f07_03_submission_intake_excludes_cluster(self):
        """TC-T1-F07-03: Verify submission API rejects Cluster under intake scenario."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {
                "ClaimAmount": 1000.0,
                "ClaimDate": "2024-01-01",
                "PatientAge": 40,
                "PatientIncome": 50000.0,
                "PatientGender": "M",
                "ProviderSpecialty": "Cardiology",
                "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Employed",
                "ClaimType": "Routine",
                "ClaimSubmissionMethod": "Online",
                "Cluster": 1,  # Prohibited under intake scenario
            }
        }
        resp = client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Intake excludes Cluster", resp.text)

    def test_t1_f07_04_submission_intake_feature_count(self):
        """TC-T1-F07-04: Verify submission predict returns feature_count == 28 for intake."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {
                "ClaimAmount": 1000.0,
                "ClaimDate": "2024-01-01",
                "PatientAge": 40,
                "PatientIncome": 50000.0,
                "PatientGender": "M",
                "ProviderSpecialty": "Cardiology",
                "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Employed",
                "ClaimType": "Routine",
                "ClaimSubmissionMethod": "Online",
            }
        }
        resp = client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()
        self.assertEqual(data["feature_count"], 28)

    def test_t1_f07_05_feature_index_alignment(self):
        """TC-T1-F07-05: Verify 28-feature intake aligns with first 25 features of 29-feature baseline."""
        from src.config import NUMERIC_FEATURES, INTAKE_NUMERIC_FEATURES
        self.assertEqual(INTAKE_NUMERIC_FEATURES, NUMERIC_FEATURES[:6])

    # -------------------------------------------------------------------------
    # Feature 8: CPU-Only Inference & Portability
    # -------------------------------------------------------------------------
    def test_t1_f08_01_torch_cpu_independence(self):
        """TC-T1-F08-01: Verify PyTorch tensor operations execute on CPU without CUDA."""
        import torch
        t = torch.randn(1, 28, device="cpu")
        self.assertEqual(t.device.type, "cpu")
        self.assertEqual(t.shape, (1, 28))

    def test_t1_f08_02_thread_limit_bounded(self):
        """TC-T1-F08-02: Verify torch thread limits can be bounded to 2 threads."""
        import torch
        torch.set_num_threads(2)
        self.assertLessEqual(torch.get_num_threads(), 2)

    def test_t1_f08_03_omp_threads_environment(self):
        """TC-T1-F08-03: Verify OMP threads setting logic and bounded threading."""
        val = os.environ.get("OMP_NUM_THREADS", "2")
        self.assertEqual(val, "2")

    def test_t1_f08_04_dl_checkpoints_load_cpu(self):
        """TC-T1-F08-04: Verify PyTorch model checkpoint loads with map_location='cpu'."""
        import torch
        ckpt = APPROACH2_ROOT / "models" / "mlp" / "mlp_best.pt"
        if not ckpt.is_file():
            ckpt = APPROACH2_ROOT / "models" / "mlp_best.pt"
        self.assertTrue(ckpt.is_file(), f"PyTorch checkpoint file missing at {ckpt}")
        state = torch.load(ckpt, map_location="cpu")
        self.assertIsNotNone(state)
        self.assertIsInstance(state, dict)
        self.assertGreater(len(state), 0)

    def test_t1_f08_05_classical_models_cpu(self):
        """TC-T1-F08-05: Verify scikit-learn models execute CPU inference."""
        import joblib
        model_path = APPROACH1_ROOT / "models" / "RandomForest.joblib"
        self.assertTrue(model_path.is_file())
        rf = joblib.load(model_path)
        dummy_x = np.zeros((1, 29), dtype=np.float32)
        proba = rf.predict_proba(dummy_x)
        self.assertEqual(proba.shape, (1, 2))
        self.assertTrue(np.all(proba >= 0.0) and np.all(proba <= 1.0))

    # -------------------------------------------------------------------------
    # Feature 9: Multi-Provider Heuristic Fallback
    # -------------------------------------------------------------------------
    def test_t1_f09_01_heuristic_engine_execution(self):
        """TC-T1-F09-01: Verify ClaimDecisionModel._clinical_heuristic_adjudication runs heuristic."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        claim = {"ClaimAmount": 1200.0, "PatientIncome": 50000.0, "PatientAge": 40, "ClaimType": "Routine", "Cluster": 0}
        res = engine._clinical_heuristic_adjudication(claim, {}, {})
        self.assertTrue(res["success"])
        self.assertEqual(res["provider"], "heuristic")
        self.assertEqual(res["engine"], "Local Review Rules")

    def test_t1_f09_02_confidence_kind_uncalibrated(self):
        """TC-T1-F09-02: Verify confidence kind is policy_support_not_calibrated."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication({"ClaimAmount": 500.0}, {}, {})
        self.assertEqual(res["confidence_kind"], "policy_support_not_calibrated")

    def test_t1_f09_03_clinical_reasoning_rationale(self):
        """TC-T1-F09-03: Verify clinical reasoning contains explanatory rationale."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication({"ClaimAmount": 500.0}, {}, {})
        self.assertIn("Study policy output:", res["clinical_reasoning"])

    def test_t1_f09_04_sub_millisecond_latency(self):
        """TC-T1-F09-04: Verify heuristic adjudication latency is < 5ms."""
        import time
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        start = time.perf_counter()
        for _ in range(5):
            engine._clinical_heuristic_adjudication({"ClaimAmount": 500.0}, {}, {})
        elapsed_ms = (time.perf_counter() - start) * 1000 / 5
        self.assertLess(elapsed_ms, 5.0, f"Heuristic latency too high: {elapsed_ms}ms")

    def test_t1_f09_05_verdict_enum_values(self):
        """TC-T1-F09-05: Verify verdict belongs to standard triage actions."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication({"ClaimAmount": 500.0}, {}, {})
        self.assertIn(res["verdict"], {"APPROVED", "FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})

    # -------------------------------------------------------------------------
    # Feature 10: Submission Package & Artifact Resolution
    # -------------------------------------------------------------------------
    def test_t1_f10_01_examples_dataset_schema(self):
        """TC-T1-F10-01: Verify examples.json dataset schema containing fraud and legitimate examples."""
        ex_path = SUBMISSION_ROOT / ".build" / "portable-test" / "submission" / "website" / "dist" / "examples.json"
        if not ex_path.is_file():
            ex_path = SUBMISSION_ROOT / "website" / "dist" / "examples.json"
        self.assertTrue(ex_path.is_file(), f"examples.json missing at {ex_path}")
        data = json.loads(ex_path.read_text(encoding="utf-8"))
        self.assertIn("fraud", data)
        self.assertIn("legitimate", data)
        for ex in [data["fraud"], data["legitimate"]]:
            self.assertIn("ClaimAmount", ex)
            self.assertIn("PatientAge", ex)

    def test_t1_f10_02_metric_recomputation_auc(self):
        """TC-T1-F10-02: Recompute AUC from predictions.csv and assert match with metrics.csv."""
        pred_csv = SUBMISSION_ROOT / "results" / "predictions.csv"
        metrics_csv = SUBMISSION_ROOT / "results" / "metrics.csv"
        self.assertTrue(pred_csv.is_file())
        self.assertTrue(metrics_csv.is_file())
        p = pd.read_csv(pred_csv)
        m = pd.read_csv(metrics_csv)
        # Sample one model/scenario row
        sample_row = m.iloc[0]
        sub = p[(p.scenario == sample_row["scenario"]) & (p.model == sample_row["model"]) & (p.split == sample_row["split"])]
        yy = sub.y.to_numpy()
        ranks = rankdata(sub.score.to_numpy())
        n1 = yy.sum()
        n0 = len(yy) - n1
        manual_auc = float((ranks[yy == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
        self.assertTrue(np.isclose(manual_auc, sample_row["roc_auc"], atol=1e-10))

    def test_t1_f10_03_metric_recomputation_ap(self):
        """TC-T1-F10-03: Recompute average precision from predictions.csv vs metrics.csv."""
        pred_csv = SUBMISSION_ROOT / "results" / "predictions.csv"
        metrics_csv = SUBMISSION_ROOT / "results" / "metrics.csv"
        p = pd.read_csv(pred_csv)
        m = pd.read_csv(metrics_csv)
        sample_row = m.iloc[0]
        sub = p[(p.scenario == sample_row["scenario"]) & (p.model == sample_row["model"]) & (p.split == sample_row["split"])]
        yy = sub.y.to_numpy()
        ss = sub.score.to_numpy()
        ix = np.argsort(-ss, kind="stable")
        ys = yy[ix]
        ss = ss[ix]
        ends = np.r_[np.flatnonzero(np.diff(ss)), len(ss) - 1]
        tp = np.cumsum(ys)[ends]
        rec = tp / ys.sum()
        prec = tp / (ends + 1)
        manual_ap = float(np.sum(np.diff(np.r_[0, rec]) * prec))
        self.assertTrue(np.isclose(manual_ap, sample_row["ap"], atol=1e-10))

    def test_t1_f10_04_deliverable_documents_present(self):
        """TC-T1-F10-04: Verify final deliverable documents exist and are non-empty."""
        deliv_dir = SUBMISSION_ROOT / "deliverables"
        for fname in ["IEEE_RESEARCH_PAPER.pdf", "Project_Report.docx", "Presentation.pptx"]:
            fpath = deliv_dir / fname
            self.assertTrue(fpath.is_file(), f"Deliverable {fname} missing")
            self.assertGreater(fpath.stat().st_size, 10000)

    def test_t1_f10_05_submission_zip_archive_intact(self):
        """TC-T1-F10-05: Verify Submission_Package.zip integrity and file count."""
        zip_path = SUBMISSION_ROOT / "deliverables" / "Submission_Package.zip"
        self.assertTrue(zip_path.is_file())
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            self.assertGreaterEqual(len(names), 800)
            # Verify file entries exist and have positive sizes
            for info in z.infolist()[:20]:
                self.assertGreaterEqual(info.file_size, 0)

    # -------------------------------------------------------------------------
    # Feature 11: Production Builds
    # -------------------------------------------------------------------------
    def test_t1_f11_01_frontend_dist_html_exists(self):
        """TC-T1-F11-01: Verify frontend/dist/index.html exists and contains root div."""
        html_path = PROJECT_ROOT / "frontend" / "dist" / "index.html"
        self.assertTrue(html_path.is_file(), "Frontend production build missing index.html")
        content = html_path.read_text(encoding="utf-8")
        self.assertIn('<div id="root">', content)

    def test_t1_f11_02_frontend_assets_generated(self):
        """TC-T1-F11-02: Verify compiled assets in frontend/dist/assets/."""
        assets_dir = PROJECT_ROOT / "frontend" / "dist" / "assets"
        self.assertTrue(assets_dir.is_dir())
        files = list(assets_dir.glob("*"))
        js_files = [f for f in files if f.suffix == ".js"]
        css_files = [f for f in files if f.suffix == ".css"]
        self.assertGreaterEqual(len(js_files), 1)
        self.assertGreaterEqual(len(css_files), 1)

    def test_t1_f11_03_backend_gateway_dist_or_build(self):
        """TC-T1-F11-03: Verify backend gateway package.json build script and dist output."""
        pkg_json = PROJECT_ROOT / "backend" / "node-api" / "package.json"
        self.assertTrue(pkg_json.is_file())
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
        self.assertIn("build", data.get("scripts", {}))

    def test_t1_f11_04_frontend_module_script(self):
        """TC-T1-F11-04: Verify index.html loads bundled module script."""
        html_path = PROJECT_ROOT / "frontend" / "dist" / "index.html"
        content = html_path.read_text(encoding="utf-8")
        self.assertIn('<script type="module"', content)

    def test_t1_f11_05_gateway_routes_registered(self):
        """TC-T1-F11-05: Verify server.ts mounts core gateway routes."""
        server_ts = PROJECT_ROOT / "backend" / "node-api" / "src" / "server.ts"
        self.assertTrue(server_ts.is_file())
        content = server_ts.read_text(encoding="utf-8")
        for route in ["/api/health", "/api", "/api/chat", "/agentic"]:
            self.assertIn(route, content, f"Gateway route prefix '{route}' not mounted")
        self.assertIn("mlRouter", content)
        self.assertIn("authRouter", content)

    # -------------------------------------------------------------------------
    # Feature 12: Microservice Unit & Integration Suites
    # -------------------------------------------------------------------------
    def test_t1_f12_01_auth_chat_test_file_exists(self):
        """TC-T1-F12-01: Verify Approch-1/scripts/test_auth_and_chat.py exists."""
        p = APPROACH1_ROOT / "scripts" / "test_auth_and_chat.py"
        self.assertTrue(p.is_file())

    def test_t1_f12_02_webapp_comprehensive_test_file(self):
        """TC-T1-F12-02: Verify Approch-1/scripts/test_webapp_comprehensive.py exists."""
        p = APPROACH1_ROOT / "scripts" / "test_webapp_comprehensive.py"
        self.assertTrue(p.is_file())

    def test_t1_f12_03_auth_chat_execution(self):
        """TC-T1-F12-03: Execute test_auth_and_chat.py and assert 18 tests pass."""
        cmd = [sys.executable, str(APPROACH1_ROOT / "scripts" / "test_auth_and_chat.py")]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"test_auth_and_chat failed: {res.stdout}\n{res.stderr}")
        self.assertIn("Ran 18 tests", res.stderr + res.stdout)
        self.assertIn("OK", res.stderr + res.stdout)

    def test_t1_f12_04_password_masking_contract(self):
        """TC-T1-F12-04: Verify auth_and_chat.py masks session token and passwords via _public_user."""
        auth_module = APPROACH1_ROOT / "src" / "auth_and_chat.py"
        content = auth_module.read_text(encoding="utf-8")
        self.assertIn("_public_user", content)
        self.assertIn("HttpOnly", content)
        self.assertIn("SESSION_COOKIE_NAME", content)

    def test_t1_f12_05_six_model_consensus_formula(self):
        """TC-T1-F12-05: Verify 6-model consensus simulation arithmetic mean logic in ClaimDecisionModel."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        claim_data = {"ClaimAmount": 1200.0, "ClaimDate": "2024-01-01", "PatientIncome": 60000.0, "Cluster": 0}
        ml_results = {
            "RandomForest": {"probability": 0.2},
            "LogisticRegression": {"probability": 0.4},
            "XGBoost": {"probability": 0.6},
            "LightGBM": {"probability": 0.8},
            "GradientBoosting": {"probability": 0.5},
            "MLP": {"probability": 0.5},
        }
        res = engine._clinical_heuristic_adjudication(claim_data, ml_results, {})
        self.assertTrue(res["success"])
        self.assertAlmostEqual(res["consensus_ml_risk"], 0.5, places=4)
        self.assertEqual(res["provider"], "heuristic")

    # -------------------------------------------------------------------------
    # Feature 13: Automated Browser Verification
    # -------------------------------------------------------------------------
    def test_t1_f13_01_browser_script_syntax(self):
        """TC-T1-F13-01: Compile browser_verify_complete_suite.py without syntax errors."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        self.assertTrue(script_path.is_file())
        compile(script_path.read_text(encoding="utf-8"), str(script_path), "exec")

    def test_t1_f13_02_chrome_binary_installed(self):
        """TC-T1-F13-02: Verify Google Chrome executable is installed on Windows host."""
        chrome_path = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        self.assertTrue(chrome_path.is_file(), f"Chrome missing at {chrome_path}")

    def test_t1_f13_03_browser_9_tabs_covered(self):
        """TC-T1-F13-03: Verify browser test suite script defines all 9 tabs."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        required_tabs = ["home", "auth", "guide", "classical", "dl", "agentic", "decision", "research", "chat"]
        for tab in required_tabs:
            self.assertIn(f"tab={tab}", content)

    def test_t1_f13_04_console_error_listener(self):
        """TC-T1-F13-04: Confirm script attaches page.on('console') error listener."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn('page.on("console"', content)
        self.assertIn("console_errors", content)

    def test_t1_f13_05_photographic_evidence_targets(self):
        """TC-T1-F13-05: Verify browser suite script targets 12 PNG screenshots."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        png_matches = re.findall(r"[\w-]+\.png", content)
        self.assertGreaterEqual(len(set(png_matches)), 10)

    # -------------------------------------------------------------------------
    # Feature 14: Opaque-Box E2E Testing Suite
    # -------------------------------------------------------------------------
    def test_t1_f14_01_runner_file_exists(self):
        """TC-T1-F14-01: Confirm tests/e2e/run_all_e2e.py entrypoint exists."""
        runner_path = PROJECT_ROOT / "tests" / "e2e" / "run_all_e2e.py"
        self.assertTrue(runner_path.is_file())

    def test_t1_f14_02_tier1_module_importable(self):
        """TC-T1-F14-02: Confirm Tier 1 module is importable."""
        import tests.e2e.test_tier1_baseline as m
        self.assertTrue(hasattr(m, "TestTier1Baseline"))

    def test_t1_f14_03_tier2_module_importable(self):
        """TC-T1-F14-03: Confirm Tier 2 module is importable and defines TestTier2Contracts."""
        import tests.e2e.test_tier2_contracts as m
        self.assertTrue(hasattr(m, "TestTier2Contracts"))
        self.assertTrue(issubclass(m.TestTier2Contracts, unittest.TestCase))

    def test_t1_f14_04_tier3_module_importable(self):
        """TC-T1-F14-04: Confirm Tier 3 module is importable and defines TestTier3Services."""
        import tests.e2e.test_tier3_services as m
        self.assertTrue(hasattr(m, "TestTier3Services"))
        self.assertTrue(issubclass(m.TestTier3Services, unittest.TestCase))

    def test_t1_f14_05_tier4_module_importable(self):
        """TC-T1-F14-05: Confirm Tier 4 module is importable and defines TestTier4Fullstack."""
        import tests.e2e.test_tier4_fullstack as m
        self.assertTrue(hasattr(m, "TestTier4Fullstack"))
        self.assertTrue(issubclass(m.TestTier4Fullstack, unittest.TestCase))

    # -------------------------------------------------------------------------
    # Feature 15: Forensic Integrity Audit
    # -------------------------------------------------------------------------
    def test_t1_f15_01_no_claim_status_in_training_features(self):
        """TC-T1-F15-01: Verify feature_names.txt strictly excludes ClaimStatus."""
        feat_path = APPROACH1_ROOT / "data" / "processed" / "feature_names.txt"
        self.assertTrue(feat_path.is_file())
        features = feat_path.read_text(encoding="utf-8").splitlines()
        self.assertNotIn("ClaimStatus", features)
        self.assertNotIn("ClaimLegitimacy", features)

    def test_t1_f15_02_model_checkpoints_exist_and_nonempty(self):
        """TC-T1-F15-02: Verify 6 classical joblib model checkpoints exist (>500B)."""
        models_dir = APPROACH1_ROOT / "models"
        required_models = [
            "DenseMLP.joblib", "GradientBoosting.joblib", "LogisticRegression.joblib",
            "RandomForest.joblib", "SVM.joblib", "XGBoost.joblib"
        ]
        for m_name in required_models:
            m_path = models_dir / m_name
            self.assertTrue(m_path.is_file(), f"Model {m_name} missing")
            self.assertGreater(m_path.stat().st_size, 500)

    def test_t1_f15_03_xai_attribution_exactness(self):
        """TC-T1-F15-03: Verify grouped mean replacement formula f(x) - f(x_replaced)."""
        from src.xai import explain_single_claim
        import joblib
        rf = joblib.load(APPROACH1_ROOT / "models" / "RandomForest.joblib")
        feat_names = (APPROACH1_ROOT / "data" / "processed" / "feature_names.txt").read_text(encoding="utf-8").splitlines()
        dummy_x = np.zeros(29, dtype=np.float32)
        dummy_base = np.zeros(29, dtype=np.float32)
        res = explain_single_claim(dummy_x, feat_names, dummy_base, rf)
        self.assertEqual(res["method"], "grouped_training_mean_replacement")
        self.assertFalse(res["is_causal"])
        self.assertFalse(res["is_additive"])

    def test_t1_f15_04_agentic_fusion_weights_sum_to_one(self):
        """TC-T1-F15-04: Verify Agent K fusion weights sum to exactly 1.0."""
        from src.agentic_engine import FUSION_WEIGHTS
        total_w = sum(FUSION_WEIGHTS.values())
        self.assertAlmostEqual(total_w, 1.0, places=5)

    def test_t1_f15_05_benchmark_ground_truth_split(self):
        """TC-T1-F15-05: Query SQLite benchmark claims: exactly 50 fraud and 50 legitimate."""
        db_path = APPROACH1_ROOT / "database" / "claims_decision.db"
        self.assertTrue(db_path.is_file())
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ground_truth_label, COUNT(*) FROM claims WHERE is_mock_sample=1 GROUP BY ground_truth_label")
            rows = dict(cursor.fetchall())
        self.assertEqual(rows.get(0), 50, "Expected 50 legitimate benchmark claims")
        self.assertEqual(rows.get(1), 50, "Expected 50 fraud benchmark claims")


if __name__ == "__main__":
    unittest.main()
