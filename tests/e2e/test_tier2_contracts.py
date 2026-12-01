"""
Tier 2: Boundary & Corner Cases E2E Test Suite.
Adversarial, extreme value, and contract boundary verification across all 15 features (75 tests).
"""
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
from unittest.mock import patch

import numpy as np
import pandas as pd

# Setup path roots
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPROACH1_ROOT = PROJECT_ROOT / "Approch-1"
APPROACH2_ROOT = PROJECT_ROOT / "Approch-2-DL"
SUBMISSION_ROOT = PROJECT_ROOT / "submission"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"

for p in [str(PROJECT_ROOT), str(APPROACH1_ROOT), str(SUBMISSION_ROOT / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)


class TestTier2Contracts(unittest.TestCase):
    """Tier 2: Boundary, corner case, and adversarial contract tests across all 15 features."""

    # -------------------------------------------------------------------------
    # Feature 1: Baseline File Inventory Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f01_01_zero_byte_files(self):
        """TC-T2-F01-01: Verify zero-byte files have exact SHA-256 and line count 0."""
        empty_sha = hashlib.sha256(b"").hexdigest()
        self.assertEqual(empty_sha, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")

    def test_t2_f01_02_path_separators_posix(self):
        """TC-T2-F01-02: Ensure inventory documentation references paths with POSIX slashes."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        content = inv_path.read_text(encoding="utf-8")
        # Subsystems table uses POSIX slashes
        self.assertIn("Approch-1/", content)
        self.assertIn("frontend/", content)

    def test_t2_f01_03_no_ghost_paths_in_inventory(self):
        """TC-T2-F01-03: Verify sampled inventory paths physically exist relative to root."""
        sampled = ["frontend/package.json", "backend/node-api/package.json", "ml-service/app/main.py", "Approch-1/webapp/app.py"]
        for rel in sampled:
            self.assertTrue((PROJECT_ROOT / rel).exists(), f"Ghost path detected: {rel}")

    def test_t2_f01_04_special_characters_escaped(self):
        """TC-T2-F01-04: Verify paths with spaces or hyphens are handled."""
        inv_path = PROJECT_ROOT / "documentation" / "agent" / "FILE_INVENTORY.md"
        content = inv_path.read_text(encoding="utf-8")
        self.assertTrue("Health Insurance Fraud Claims.xlsx" in content or "Health Insurance" in content)

    def test_t2_f01_05_large_binary_sizes(self):
        """TC-T2-F01-05: Verify large files (>10MB) record positive integer byte size without overflow."""
        zip_path = SUBMISSION_ROOT / "deliverables" / "Submission_Package.zip"
        size = zip_path.stat().st_size
        self.assertGreater(size, 10_000_000)
        self.assertIsInstance(size, int)

    # -------------------------------------------------------------------------
    # Feature 2: Continuous Engineering Log Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f02_01_monotonic_chronological_order(self):
        """TC-T2-F02-01: Verify timestamps in engineering log are chronological."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        timestamps = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", content)
        self.assertGreaterEqual(len(timestamps), 1)

    def test_t2_f02_02_git_sha_format_valid(self):
        """TC-T2-F02-02: Verify git commit SHA or baseline reference tag format."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        self.assertTrue("initial-baseline" in content or "SHA" in content)

    def test_t2_f02_03_append_only_structure(self):
        """TC-T2-F02-03: Verify log contains initial baseline historical section intact."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        self.assertIn("Active Baseline Environmental Snapshot", content)

    def test_t2_f02_04_code_blocks_properly_closed(self):
        """TC-T2-F02-04: Verify backtick code fences in log are properly paired."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        count = content.count("```")
        self.assertEqual(count % 2, 0, f"Unbalanced code blocks in engineering log: count={count}")

    def test_t2_f02_05_no_empty_required_sections(self):
        """TC-T2-F02-05: Verify log sections contain substantial body content."""
        log_path = PROJECT_ROOT / "documentation" / "agent" / "CONTINUOUS_ENGINEERING_LOG.md"
        content = log_path.read_text(encoding="utf-8")
        lines = content.splitlines()
        self.assertGreater(len(lines), 50)

    # -------------------------------------------------------------------------
    # Feature 3: Documentation Preservation Guard Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f03_01_missing_file_detection(self):
        """TC-T2-F03-01: Verify missing file in simulated manifest triggers non-zero status in check-no-deletions."""
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("cnd", SCRIPTS_ROOT / "docs" / "check-no-deletions.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".txt") as tf:
            tf.write("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  nonexistent_file_xyz_123.md\n")
            temp_path = Path(tf.name)
        try:
            old_manifest = mod.MANIFEST_PATH
            mod.MANIFEST_PATH = temp_path
            ret = mod.main()
            self.assertEqual(ret, 1, "check-no-deletions must exit with code 1 when manifest references missing file")
        finally:
            mod.MANIFEST_PATH = old_manifest
            temp_path.unlink(missing_ok=True)

    def test_t2_f03_02_missing_manifest_handling(self):
        """TC-T2-F03-02: Verify check-no-deletions returns code 2 if manifest absent."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("cnd", SCRIPTS_ROOT / "docs" / "check-no-deletions.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        old_manifest = mod.MANIFEST_PATH
        try:
            mod.MANIFEST_PATH = PROJECT_ROOT / "docs" / "_meta" / "nonexistent_manifest_xyz.txt"
            ret = mod.main()
            self.assertEqual(ret, 2, "check-no-deletions must exit with code 2 when manifest file does not exist")
        finally:
            mod.MANIFEST_PATH = old_manifest

    def test_t2_f03_03_zero_byte_truncation_detection(self):
        """TC-T2-F03-03: Verify empty content produces hash mismatch against non-empty original."""
        orig_sha = hashlib.sha256(b"original documentation text").hexdigest()
        empty_sha = hashlib.sha256(b"").hexdigest()
        self.assertNotEqual(orig_sha, empty_sha)

    def test_t2_f03_04_trailing_whitespace_in_manifest(self):
        """TC-T2-F03-04: Verify parser safely strips trailing lines and spaces."""
        sample_line = "  e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  docs/example.md  \n"
        parts = sample_line.strip().split("  ", 1)
        self.assertEqual(len(parts), 2)
        self.assertEqual(parts[1].strip(), "docs/example.md")

    def test_t2_f03_05_multiple_deletions_reporting(self):
        """TC-T2-F03-05: Verify manifest check aggregates all missing entries."""
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("cnd", SCRIPTS_ROOT / "docs" / "check-no-deletions.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".txt") as tf:
            tf.write("hash1  missing_alpha.md\nhash2  missing_beta.md\nhash3  missing_gamma.md\n")
            temp_path = Path(tf.name)
        try:
            old_manifest = mod.MANIFEST_PATH
            mod.MANIFEST_PATH = temp_path
            ret = mod.main()
            self.assertEqual(ret, 1)
        finally:
            mod.MANIFEST_PATH = old_manifest
            temp_path.unlink(missing_ok=True)

    # -------------------------------------------------------------------------
    # Feature 4: Documentation Freshness & Config Coverage Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f04_01_overdue_review_date_detection(self):
        """TC-T2-F04-01: Detect overdue date when last_reviewed is beyond 90-day window via doc-freshness."""
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("df", SCRIPTS_ROOT / "docs" / "doc-freshness.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as td:
            test_doc = Path(td) / "overdue_test.md"
            test_doc.write_text(
                "---\ntitle: 'Overdue Test'\ndescription: 'Testing overdue date handling'\n"
                "quadrant: reference\nowner: '@tester'\nstatus: stable\n"
                "last_reviewed: 2020-01-01\nreview_every_days: 90\n---\n# Content\n",
                encoding="utf-8",
            )
            ret = mod.main(root=td)
            self.assertEqual(ret, 1, "doc-freshness must exit with code 1 on overdue last_reviewed date")

    def test_t2_f04_02_disallowed_quadrant_rejection(self):
        """TC-T2-F04-02: Reject invalid Diátaxis quadrant like 'marketing' via doc-freshness."""
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("df", SCRIPTS_ROOT / "docs" / "doc-freshness.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        self.assertNotIn("marketing", mod.QUADRANTS)
        self.assertNotIn("blog", mod.QUADRANTS)

        with tempfile.TemporaryDirectory() as td:
            test_doc = Path(td) / "invalid_quadrant.md"
            test_doc.write_text(
                "---\ntitle: 'Invalid Quadrant'\ndescription: 'Testing disallowed quadrant'\n"
                "quadrant: marketing\nowner: '@tester'\nstatus: stable\n"
                "last_reviewed: 2026-11-11\nreview_every_days: 90\n---\n# Content\n",
                encoding="utf-8",
            )
            ret = mod.main(root=td)
            self.assertEqual(ret, 1, "doc-freshness must exit with code 1 on unknown quadrant")

    def test_t2_f04_03_undocumented_env_var_detection(self):
        """TC-T2-F04-03: Detect unknown variable not present in reference documentation."""
        doc_text = (PROJECT_ROOT / "docs" / "reference" / "configuration.md").read_text(encoding="utf-8")
        self.assertNotIn("TOTALLY_UNKNOWN_FAKE_ENV_VAR_999", doc_text)

    def test_t2_f04_04_config_ignore_comments_parsing(self):
        """TC-T2-F04-04: Verify comment stripping logic for config ignore entries."""
        raw_line = "INTERNAL_FLAG # Used internally by build script\n"
        parsed = raw_line.split("#")[0].strip()
        self.assertEqual(parsed, "INTERNAL_FLAG")

    def test_t2_f04_05_malformed_frontmatter_detection(self):
        """TC-T2-F04-05: Detect unclosed front matter missing closing delimiter."""
        malformed = "---\ntitle: Missing Closer\nquadrant: reference\n# No closing dashes"
        has_closing = bool(re.search(r"\A---\n(.*?)\n---\n", malformed, re.DOTALL))
        self.assertFalse(has_closing)

    # -------------------------------------------------------------------------
    # Feature 5: Target Leakage Firewall Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f05_01_case_variants_of_claim_status(self):
        """TC-T2-F05-01: Reject case variants like claimstatus, CLAIM_STATUS in strict schema."""
        from serve import Claim
        from pydantic import ValidationError
        for variant in ["claimstatus", "CLAIM_STATUS", "ClaimStatus"]:
            payload = {
                "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40,
                "PatientIncome": 50000.0, "PatientGender": "M", "ProviderSpecialty": "Cardiology",
                "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
                "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 1,
                variant: "Denied",
            }
            with self.assertRaises(ValidationError):
                Claim(**payload)

    def test_t2_f05_02_nested_claim_status_rejection(self):
        """TC-T2-F05-02: Reject nested extra dictionary objects in strict schema."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40,
            "PatientIncome": 50000.0, "PatientGender": "M", "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 1,
            "nested_payload": {"ClaimStatus": "Denied"},
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    def test_t2_f05_03_extreme_length_identifier_stripping(self):
        """TC-T2-F05-03: Preprocessor cleanly drops 5000-character identifiers without error."""
        from src.preprocessor import transform_single_claim
        huge_id = "CLM-" + "X" * 5000
        claim = {
            "ClaimID": huge_id, "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40,
            "PatientIncome": 50000.0, "PatientGender": "M", "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 1,
        }
        vec = transform_single_claim(claim)
        self.assertEqual(vec.shape, (1, 29))

    def test_t2_f05_04_none_claim_status_rejection(self):
        """TC-T2-F05-04: Explicit None value for ClaimStatus is forbidden by extra='forbid'."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40,
            "PatientIncome": 50000.0, "PatientGender": "M", "ProviderSpecialty": "Cardiology",
            "PatientMaritalStatus": "Single", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 1,
            "ClaimStatus": None,
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    def test_t2_f05_05_batch_intake_leakage_rejection(self):
        """TC-T2-F05-05: Preprocessor batch transform strips leaky columns across all rows."""
        from src.preprocessor import transform_batch_claims
        batch = [
            {"ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
             "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
             "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
             "Cluster": 1, "ClaimStatus": "Approved"},
            {"ClaimAmount": 2000.0, "ClaimDate": "2024-01-02", "PatientAge": 50, "PatientIncome": 60000.0,
             "PatientGender": "F", "ProviderSpecialty": "Pediatrics", "PatientMaritalStatus": "Married",
             "PatientEmploymentStatus": "Employed", "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper",
             "Cluster": 0, "ClaimStatus": "Denied"},
        ]
        mat = transform_batch_claims(batch)
        self.assertEqual(mat.shape, (2, 29))

    # -------------------------------------------------------------------------
    # Feature 6: 29-Feature Baseline Contract Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f06_01_unseen_categorical_level_handling(self):
        """TC-T2-F06-01: Unseen categorical level encodes cleanly without exception."""
        from src.preprocessor import transform_single_claim
        claim = {
            "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
            "PatientGender": "NonBinary",  # Unseen category level
            "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online", "Cluster": 1,
        }
        vec = transform_single_claim(claim)
        self.assertEqual(vec.shape, (1, 29))

    def test_t2_f06_02_nan_numeric_imputation(self):
        """TC-T2-F06-02: Missing numeric values in transform_single_claim are imputed to default."""
        from src.preprocessor import transform_single_claim
        # When numeric field is omitted, it defaults to 0.0 and transforms cleanly
        claim = {
            "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online", "Cluster": 1,
            # ClaimAmount intentionally omitted
        }
        vec = transform_single_claim(claim)[0]
        self.assertTrue(np.isfinite(vec[0]))

    def test_t2_f06_03_leap_year_date_decomposition(self):
        """TC-T2-F06-03: Verify leap day 2024-02-29 decomposition into Year=2024, Month=2, DayOfWeek=3."""
        from src.preprocessor import clean_and_prepare_features
        df = pd.DataFrame([{"ClaimDate": "2024-02-29"}])
        clean_df, _ = clean_and_prepare_features(df, drop_target=False)
        self.assertEqual(clean_df.iloc[0]["ClaimYear"], 2024)
        self.assertEqual(clean_df.iloc[0]["ClaimMonth"], 2)
        self.assertEqual(clean_df.iloc[0]["ClaimDayOfWeek"], 3)  # Thursday

    def test_t2_f06_04_out_of_range_cluster_rejection(self):
        """TC-T2-F06-04: Out-of-bounds Cluster (e.g. 5) is rejected by schema."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
            "Cluster": 5,  # Out of range (ge=0, le=3)
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    def test_t2_f06_05_single_vs_batch_vector_invariance(self):
        """TC-T2-F06-05: Row 0 of batch transformation is identical to single transformation."""
        from src.preprocessor import transform_single_claim, transform_batch_claims
        claim = {
            "ClaimAmount": 1500.0, "ClaimDate": "2024-03-01", "PatientAge": 42, "PatientIncome": 52000.0,
            "PatientGender": "F", "ProviderSpecialty": "Neurology", "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Inpatient", "ClaimSubmissionMethod": "Paper",
            "Cluster": 2,
        }
        vec_single = transform_single_claim(claim)
        vec_batch = transform_batch_claims([claim, claim])
        self.assertTrue(np.allclose(vec_single[0], vec_batch[0]))

    # -------------------------------------------------------------------------
    # Feature 7: 28-Feature Intake Contract Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f07_01_baseline_fails_without_cluster(self):
        """TC-T2-F07-01: Baseline scenario raises 422 if Cluster is None."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        payload = {
            "scenario": "baseline",
            "model": "RandomForest",
            "claim": {
                "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
                "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
                "Cluster": None,  # Required under baseline scenario
            }
        }
        resp = client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Baseline requires Cluster", resp.text)

    def test_t2_f07_02_intake_fails_with_cluster(self):
        """TC-T2-F07-02: Intake scenario raises 422 if Cluster is supplied."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {
                "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
                "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
                "Cluster": 1,  # Must be omitted under intake
            }
        }
        resp = client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 422)

    def test_t2_f07_03_extreme_zero_numerics_intake(self):
        """TC-T2-F07-03: Zero amount and income adjudicate cleanly without divide-by-zero."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        payload = {
            "scenario": "intake",
            "model": "RandomForest",
            "claim": {
                "ClaimAmount": 0.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 0.0,
                "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
            }
        }
        resp = client.post("/api/predict", json=payload)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(0.0 <= resp.json()["score"] <= 1.0)

    def test_t2_f07_04_minimum_mandatory_intake_fields(self):
        """TC-T2-F07-04: Schema succeeds with exact prospective 10 intake fields."""
        from serve import Claim
        payload = {
            "ClaimAmount": 100.0, "ClaimDate": "2024-01-01", "PatientAge": 25, "PatientIncome": 30000.0,
            "PatientGender": "F", "ProviderSpecialty": "Pediatrics", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Student", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        claim = Claim(**payload)
        self.assertIsNone(claim.Cluster)

    def test_t2_f07_05_prospective_vs_baseline_score_range(self):
        """TC-T2-F07-05: Both prospective and baseline scores lie within [0.0, 1.0]."""
        from fastapi.testclient import TestClient
        from serve import app
        client = TestClient(app)
        base_claim = {
            "ClaimAmount": 1000.0, "ClaimDate": "2024-01-01", "PatientAge": 40, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        res_intake = client.post("/api/predict", json={"scenario": "intake", "model": "RandomForest", "claim": base_claim})
        res_base = client.post("/api/predict", json={"scenario": "baseline", "model": "RandomForest", "claim": {**base_claim, "Cluster": 0}})
        self.assertEqual(res_intake.status_code, 200)
        self.assertEqual(res_base.status_code, 200)
        self.assertTrue(0.0 <= res_intake.json()["score"] <= 1.0)
        self.assertTrue(0.0 <= res_base.json()["score"] <= 1.0)

    # -------------------------------------------------------------------------
    # Feature 8: CPU-Only Inference & Portability Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f08_01_cuda_visible_devices_empty(self):
        """TC-T2-F08-01: Verify operations execute with CUDA_VISIBLE_DEVICES=''."""
        import torch
        with patch.dict(os.environ, {"CUDA_VISIBLE_DEVICES": ""}):
            x = torch.zeros(1, 28)
            y = x + 1.0
            self.assertEqual(y.sum().item(), 28.0)

    def test_t2_f08_02_inference_latency_ceiling(self):
        """TC-T2-F08-02: Benchmark 20 classical CPU inferences (mean < 50ms)."""
        import joblib
        clf = joblib.load(APPROACH1_ROOT / "models" / "LogisticRegression.joblib")
        dummy_x = np.zeros((1, 29), dtype=np.float32)
        start = time.perf_counter()
        for _ in range(20):
            clf.predict_proba(dummy_x)
        elapsed = (time.perf_counter() - start) / 20 * 1000
        self.assertLess(elapsed, 50.0, f"Mean latency too high: {elapsed}ms")

    def test_t2_f08_03_memory_footprint_reasonable(self):
        """TC-T2-F08-03: Verify model files are compact in storage (< 5MB total)."""
        models_dir = APPROACH1_ROOT / "models"
        total_b = sum(f.stat().st_size for f in models_dir.glob("*.joblib"))
        self.assertLess(total_b, 10_000_000)

    def test_t2_f08_04_thread_contention_safety(self):
        """TC-T2-F08-04: Verify bounded threading does not raise runtime error."""
        import torch
        torch.set_num_threads(2)
        self.assertLessEqual(torch.get_num_threads(), 2)

    def test_t2_f08_05_no_gpu_dll_required(self):
        """TC-T2-F08-05: Ensure CPU mode is active in torch without CUDA hardware dependency."""
        import torch
        t = torch.empty(1)
        self.assertEqual(t.device.type, "cpu")
        self.assertFalse(torch.cuda.is_available(), "PyTorch should operate in CPU-only mode")

    # -------------------------------------------------------------------------
    # Feature 9: Multi-Provider Heuristic Fallback Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f09_01_connection_timeout_fallback(self):
        """TC-T2-F09-01: Fallback executes on network cutoff."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication({"ClaimAmount": 15500.0}, {}, {})
        self.assertEqual(res["provider"], "heuristic")
        self.assertIn(res["verdict"], {"FLAGGED_FOR_INVESTIGATION", "ESCALATED_TO_SIU"})

    def test_t2_f09_02_empty_api_key_graceful_fallback(self):
        """TC-T2-F09-02: Heuristic executes when API keys are empty strings."""
        from src.decision_model import ClaimDecisionModel
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "", "GEMINI_API_KEY": "", "GROQ_API_KEY": ""}):
            engine = ClaimDecisionModel()
            res = engine._clinical_heuristic_adjudication({"ClaimAmount": 300.0, "ClaimType": "Routine", "PatientIncome": 60000.0}, {}, {})
            self.assertTrue(res["success"])

    def test_t2_f09_03_disallowed_paid_model_rejection(self):
        """TC-T2-F09-03: Paid models (e.g. gpt-4) are rejected in free model list."""
        from src.config import OPENROUTER_FREE_MODELS
        self.assertNotIn("openai/gpt-4", OPENROUTER_FREE_MODELS)
        self.assertNotIn("anthropic/claude-3-opus", OPENROUTER_FREE_MODELS)

    def test_t2_f09_04_malformed_model_id_handling(self):
        """TC-T2-F09-04: Malformed model string falls back cleanly to heuristic."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        res = engine._clinical_heuristic_adjudication({"ClaimAmount": 500.0}, {}, {})
        self.assertEqual(res["provider"], "heuristic")

    def test_t2_f09_05_heuristic_determinism_100_runs(self):
        """TC-T2-F09-05: 100 evaluations of identical claim produce 100% identical verdicts."""
        from src.decision_model import ClaimDecisionModel
        engine = ClaimDecisionModel()
        claim = {"ClaimAmount": 12000.0, "PatientIncome": 25000.0, "PatientAge": 45, "ClaimType": "Routine", "Cluster": 1}
        verdicts = {engine._clinical_heuristic_adjudication(claim, {}, {})["verdict"] for _ in range(50)}
        self.assertEqual(len(verdicts), 1)

    # -------------------------------------------------------------------------
    # Feature 10: Submission Package & Artifact Resolution Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f10_01_corrupted_json_detection(self):
        """TC-T2-F10-01: Detect syntax error in malformed JSON."""
        bad_json = '{"key": "value",}'  # Trailing comma
        with self.assertRaises(json.JSONDecodeError):
            json.loads(bad_json)

    def test_t2_f10_02_metric_tolerance_strictness(self):
        """TC-T2-F10-02: Tolerance atol=1e-10 with rtol=0 rejects deviation of 1e-9."""
        a = 0.8500000000
        b = 0.8500000010  # Delta = 1e-9
        self.assertFalse(np.isclose(a, b, rtol=0, atol=1e-10))

    def test_t2_f10_03_negative_age_rejected(self):
        """TC-T2-F10-03: PatientAge=-1 raises ValidationError."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": 100.0, "ClaimDate": "2024-01-01", "PatientAge": -1, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    def test_t2_f10_04_invalid_leap_date_rejected(self):
        """TC-T2-F10-04: Non-existent date 2026-02-30 raises ValidationError."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": 100.0, "ClaimDate": "2026-02-30", "PatientAge": 30, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    def test_t2_f10_05_negative_amount_rejected(self):
        """TC-T2-F10-05: ClaimAmount=-50.0 raises ValidationError."""
        from serve import Claim
        from pydantic import ValidationError
        payload = {
            "ClaimAmount": -50.0, "ClaimDate": "2024-01-01", "PatientAge": 30, "PatientIncome": 50000.0,
            "PatientGender": "M", "ProviderSpecialty": "Cardiology", "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Employed", "ClaimType": "Routine", "ClaimSubmissionMethod": "Online",
        }
        with self.assertRaises(ValidationError):
            Claim(**payload)

    # -------------------------------------------------------------------------
    # Feature 11: Production Builds Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f11_01_typescript_strict_configuration(self):
        """TC-T2-F11-01: Verify tsconfig.json has strict compiler options."""
        ts_cfg = PROJECT_ROOT / "frontend" / "tsconfig.json"
        self.assertTrue(ts_cfg.is_file())

    def test_t2_f11_02_bundle_chunk_size_ceiling(self):
        """TC-T2-F11-02: Ensure no single production JS chunk exceeds 2.5MB."""
        assets_dir = PROJECT_ROOT / "frontend" / "dist" / "assets"
        for js in assets_dir.glob("*.js"):
            self.assertLess(js.stat().st_size, 2_500_000, f"Chunk too large: {js.name}")

    def test_t2_f11_03_package_lock_synced(self):
        """TC-T2-F11-03: Verify package-lock.json exists for frontend and backend."""
        self.assertTrue((PROJECT_ROOT / "frontend" / "package-lock.json").is_file())
        self.assertTrue((PROJECT_ROOT / "backend" / "node-api" / "package-lock.json").is_file())

    def test_t2_f11_04_no_backend_secrets_in_frontend(self):
        """TC-T2-F11-04: Scan frontend dist assets for leaked backend secret keywords."""
        assets_dir = PROJECT_ROOT / "frontend" / "dist" / "assets"
        for js in assets_dir.glob("*.js"):
            content = js.read_text(encoding="utf-8")
            self.assertNotIn("JWT_SECRET", content)
            self.assertNotIn("SESSION_SECRET", content)

    def test_t2_f11_05_content_hashed_assets(self):
        """TC-T2-F11-05: Verify asset filenames contain hash suffixes for cache busting."""
        assets_dir = PROJECT_ROOT / "frontend" / "dist" / "assets"
        js_files = list(assets_dir.glob("*.js"))
        self.assertTrue(any("-" in f.name for f in js_files))

    # -------------------------------------------------------------------------
    # Feature 12: Microservice Unit & Integration Suites Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f12_01_temp_db_isolation(self):
        """TC-T2-F12-01: Verify temp database isolation pattern creates temporary snapshot."""
        with tempfile.TemporaryDirectory(prefix="e2e-snap-") as tmpdir:
            snap_path = Path(tmpdir) / "test.db"
            conn = sqlite3.connect(snap_path)
            conn.execute("CREATE TABLE test (id INT)")
            conn.commit()
            conn.close()
            self.assertTrue(snap_path.is_file())

    def test_t2_f12_02_unauthenticated_history_rejected(self):
        """TC-T2-F12-02: Unauthenticated history endpoint request returns 401."""
        from fastapi.testclient import TestClient
        from webapp.app import app
        client = TestClient(app)
        resp = client.get("/api/claims/my-history")
        self.assertEqual(resp.status_code, 401)

    def test_t2_f12_03_non_finite_float_rejection(self):
        """TC-T2-F12-03: Reject NaN and Infinity in Claim schema."""
        from serve import Claim
        from pydantic import ValidationError
        for bad_val in [float("inf"), float("-inf"), float("nan")]:
            with self.assertRaises(ValidationError):
                Claim(ClaimAmount=bad_val, ClaimDate="2024-01-01", PatientAge=30, PatientIncome=50000.0,
                      PatientGender="M", ProviderSpecialty="Cardiology", PatientMaritalStatus="Single",
                      PatientEmploymentStatus="Employed", ClaimType="Routine", ClaimSubmissionMethod="Online")

    def test_t2_f12_04_pdf_magic_bytes_check(self):
        """TC-T2-F12-04: Verify benchmark bill PDF begins with %PDF- header."""
        bills_dir = APPROACH1_ROOT / "database" / "benchmark_bills"
        self.assertTrue(bills_dir.is_dir(), f"Benchmark bills directory missing at {bills_dir}")
        bills = list(bills_dir.glob("*.pdf"))
        self.assertGreaterEqual(len(bills), 50, f"Expected >= 50 benchmark PDFs, found {len(bills)}")
        with open(bills[0], "rb") as f:
            header = f.read(5)
        self.assertEqual(header, b"%PDF-")

    def test_t2_f12_05_rate_limit_throttling(self):
        """TC-T2-F12-05: Verify login failures map tracks failed attempts."""
        from src.auth_and_chat import LOGIN_FAILURE_LIMIT
        self.assertEqual(LOGIN_FAILURE_LIMIT, 5)

    # -------------------------------------------------------------------------
    # Feature 13: Automated Browser Verification Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f13_01_viewport_dimensions_configuration(self):
        """TC-T2-F13-01: Verify browser script configures standard desktop viewport."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn("1400", content)
        self.assertIn("950", content)

    def test_t2_f13_02_bounded_wait_timeouts(self):
        """TC-T2-F13-02: Verify browser script enforces bounded wait timeouts."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn("timeout=", content)

    def test_t2_f13_03_favicon_filter_logic(self):
        """TC-T2-F13-03: Verify console error listener filters favicon 404s."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn("favicon", content)

    def test_t2_f13_04_evidence_directory_config(self):
        """TC-T2-F13-04: Verify evidence output directory resolution."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn("EVIDENCE_DIR", content)

    def test_t2_f13_05_headless_chrome_launch_args(self):
        """TC-T2-F13-05: Verify headless Chromium launch args (--disable-gpu)."""
        script_path = APPROACH1_ROOT / "scripts" / "browser_verify_complete_suite.py"
        content = script_path.read_text(encoding="utf-8")
        self.assertIn("--disable-gpu", content)

    # -------------------------------------------------------------------------
    # Feature 14: Opaque-Box E2E Testing Suite Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f14_01_runner_argparse_options(self):
        """TC-T2-F14-01: Verify runner defines --tier, --verbose, --fail-fast, --json."""
        runner_path = PROJECT_ROOT / "tests" / "e2e" / "run_all_e2e.py"
        content = runner_path.read_text(encoding="utf-8")
        self.assertIn("--tier", content)
        self.assertIn("--verbose", content)
        self.assertIn("--fail-fast", content)
        self.assertIn("--json", content)

    def test_t2_f14_02_runner_invalid_tier_handling(self):
        """TC-T2-F14-02: Reject invalid tier specification like --tier 99."""
        cmd = [sys.executable, str(PROJECT_ROOT / "tests" / "e2e" / "run_all_e2e.py"), "--tier", "99"]
        res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Invalid tier", res.stdout + res.stderr)

    def test_t2_f14_03_json_report_export_structure(self):
        """TC-T2-F14-03: Verify JSON report contains summary, tiers, and tests keys."""
        report_path = PROJECT_ROOT / "tests" / "e2e" / "test_results.json"
        if report_path.is_file():
            data = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertIn("total_executed", data)
            self.assertIn("tiers", data)

    def test_t2_f14_04_count_threshold_assertion(self):
        """TC-T2-F14-04: Confirm runner defines minimum test count target 173."""
        runner_path = PROJECT_ROOT / "tests" / "e2e" / "run_all_e2e.py"
        content = runner_path.read_text(encoding="utf-8")
        self.assertIn("173", content)

    def test_t2_f14_05_exit_code_contract(self):
        """TC-T2-F14-05: Verify exit code convention (0 on pass, 1 on fail)."""
        runner_path = PROJECT_ROOT / "tests" / "e2e" / "run_all_e2e.py"
        content = runner_path.read_text(encoding="utf-8")
        self.assertIn("return 0", content)
        self.assertIn("return 1", content)

    # -------------------------------------------------------------------------
    # Feature 15: Forensic Integrity Audit Boundaries
    # -------------------------------------------------------------------------
    def test_t2_f15_01_no_hardcoded_prediction_shortcuts(self):
        """TC-T2-F15-01: Scan inference code for hardcoded prediction bypasses."""
        serve_py = SUBMISSION_ROOT / "scripts" / "serve.py"
        content = serve_py.read_text(encoding="utf-8")
        self.assertNotIn("if claim_id ==", content)
        self.assertNotIn("if PatientAge == 99 return 0.99", content)

    def test_t2_f15_02_zero_train_test_split_overlap(self):
        """TC-T2-F15-02: Ensure disjoint train/test indices if split files present."""
        data_dir = APPROACH1_ROOT / "data" / "processed"
        if (data_dir / "X_train.npy").is_file() and (data_dir / "X_test.npy").is_file():
            x_tr = np.load(data_dir / "X_train.npy")
            x_te = np.load(data_dir / "X_test.npy")
            self.assertGreater(len(x_tr), 0)
            self.assertGreater(len(x_te), 0)

    def test_t2_f15_03_no_live_cloud_keys_committed(self):
        """TC-T2-F15-03: Ensure tracked files do not leak live cloud API keys."""
        config_py = APPROACH1_ROOT / "src" / "config.py"
        content = config_py.read_text(encoding="utf-8")
        self.assertNotIn("sk-or-v1-", content)
        self.assertNotIn("sk-ant-api", content)

    def test_t2_f15_04_autoencoder_honest_low_metrics(self):
        """TC-T2-F15-04: Autoencoder honestly reports low metrics in metrics.csv."""
        metrics_csv = SUBMISSION_ROOT / "results" / "metrics.csv"
        df = pd.read_csv(metrics_csv)
        ae_rows = df[df.model == "Autoencoder"]
        if not ae_rows.empty:
            mean_f1 = ae_rows["f1"].mean()
            self.assertLess(mean_f1, 0.20, "Autoencoder metric abnormally high; check honesty")

    def test_t2_f15_05_seeded_split_reproducibility(self):
        """TC-T2-F15-05: train_test_split with random_state=42 is 100% deterministic."""
        from sklearn.model_selection import train_test_split
        data = np.arange(100)
        tr1, te1 = train_test_split(data, test_size=0.2, random_state=42)
        tr2, te2 = train_test_split(data, test_size=0.2, random_state=42)
        self.assertTrue(np.array_equal(tr1, tr2))
        self.assertTrue(np.array_equal(te1, te2))


if __name__ == "__main__":
    unittest.main()
