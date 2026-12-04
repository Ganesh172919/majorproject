"""Regression checks for release exclusions and compressed-document scanning."""
from io import BytesIO
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "submission/scripts"))
from submission_policy import private_reason, secret_findings
from package_submission import include


class ReleasePrivacyTests(unittest.TestCase):
    def test_sensitive_paths_are_denied(self):
        for name in [".env", "nested/.env.production", "private.pem", "credentials-prod.json",
                     "backend/.npmrc", "session/storage_state.json", "accounts.sqlite3-wal",
                     "test-ledger.load-users.json", "major-investigation-example.json",
                     "Approch-1/database/benchmark_bills_inr/user-claim-INR.pdf",
                     "claims.db-journal", "Health Insurance Fraud Claims.xlsx",
                     "Approch-1/data/processed/X_test.npy", "submission/data/intake_split_manifest.csv",
                     "submission/results/predictions.csv", "submission/results/analysis.json",
                     "Approch-1/evaluation/cross_paradigm_validation.json", "uploads/claim.pdf",
                     "../secret.txt", "C:/private.txt", "/private.txt"]:
            with self.subTest(name=name):
                self.assertIsNotNone(private_reason(name))

    def test_templates_and_aggregate_results_are_allowed(self):
        for name in ["Approch-1/.env.example", "submission/results/metrics.csv",
                     "documentation/readmes/Approch-1/database/dossiers/README.md",
                     "submission/models/intake/contract.json", "docs/reference/api/gateway.md"]:
            with self.subTest(name=name):
                self.assertIsNone(private_reason(name))

    def test_scan_redacts_values_in_compressed_documents(self):
        token = b"sk-" + b"a" * 40
        payload = BytesIO()
        with ZipFile(payload, "w") as archive:
            archive.writestr("word/document.xml", b"<text>" + token + b"</text>")
        result = secret_findings("report.docx", payload.getvalue())
        self.assertTrue(any(r["reason"] == "api_key" for r in result))
        self.assertNotIn(token.decode(), str(result))

    def test_nested_archive_private_entries_are_rejected(self):
        payload = BytesIO()
        with ZipFile(payload, "w") as archive:
            archive.writestr(".env", "KEY=placeholder")
        self.assertTrue(secret_findings("bundle.zip", payload.getvalue()))

    def test_package_filter_uses_privacy_policy(self):
        archive = ROOT / "submission/deliverables/Submission_Package.zip"
        manifest = ROOT / "submission/results/package_manifest.json"
        for name in [".env", "Health Insurance Fraud Claims.xlsx", "submission/results/predictions.csv"]:
            self.assertFalse(include(ROOT / name, archive, manifest))
        self.assertTrue(include(ROOT / "Approch-1/.env.example", archive, manifest))


if __name__ == "__main__":
    unittest.main()
