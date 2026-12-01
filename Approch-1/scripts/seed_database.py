"""Seed 100 empirical demo claims with measured four-paradigm telemetry.

The balanced cohort is a demonstration set, not independent clinical validation.
Batch seeding uses local rules, consumes no API quota, and never fabricates scores.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
from cross_paradigm_validation import MeasuredRuntime, core_benchmark_rows, intake_from_row
from src.billing_pdf_generator import generate_billing_pdf
from src.config import RAW_DATA_PATH
from src.database import (get_connection, init_db, save_adjudication_audit,
                          save_claim, save_evaluation, seed_sample_users)
from src.logger import get_logger

logger = get_logger("approach1.seed")
BILLS_DIR = APPROACH_ROOT / "database" / "benchmark_bills"


def seed_database(num_legit: int = 50, num_fraud: int = 50) -> dict:
    """Refresh only the core cohort; retain submitted claims and the extra cohort."""
    if (num_legit, num_fraud) != (50, 50):
        raise ValueError("Submission benchmark is frozen at 50 legitimate + 50 fraud")
    # Preflight all artifacts BEFORE modifying the existing ledger.
    runtime = MeasuredRuntime()
    samples = core_benchmark_rows(pd.read_excel(RAW_DATA_PATH))
    init_db()
    seed_sample_users()
    BILLS_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        old_bills = [r[0] for r in conn.execute(
            "SELECT billing_pdf_path FROM claims WHERE is_mock_sample = 1") if r[0]]
        # Retain the ancillary 50-case cohort separately; the primary directory
        # now contains exactly the requested 100 paired medical billing PDFs.
        extra_dir = BILLS_DIR / "extra_cohort"
        for row in conn.execute("SELECT id, billing_pdf_path FROM claims WHERE is_mock_sample = 2").fetchall():
            if not row[1]:
                continue
            source = Path(row[1])
            if not source.is_absolute():
                source = APPROACH_ROOT / source
            source = source.resolve()
            if source.is_file() and source.parent == BILLS_DIR.resolve():
                extra_dir.mkdir(exist_ok=True)
                destination = extra_dir / source.name
                source.replace(destination)
                conn.execute("UPDATE claims SET billing_pdf_path=? WHERE id=?",
                             (str(destination.relative_to(APPROACH_ROOT)).replace("\\", "/"), row[0]))
        for table in ("evaluations", "adjudication_audits"):
            conn.execute(f"DELETE FROM {table} WHERE claim_id IN (SELECT id FROM claims WHERE is_mock_sample=1)")
        conn.execute("DELETE FROM claims WHERE is_mock_sample=1")
    new_paths: set[Path] = set()
    verdicts: dict[str, int] = {}
    for sequence, (_, row) in enumerate(samples.iterrows(), 1):
        intake = intake_from_row(row)
        # Neither the target nor the ground-truth audit flag reaches inference.
        result = runtime.evaluate(intake)
        claim = {**intake, "claim_reference": f"BENCH-{1000 + sequence}",
                 "ground_truth_label": int(row.ClaimLegitimacy == "Fraud")}
        generated = Path(generate_billing_pdf(claim, BILLS_DIR))
        target = BILLS_DIR / f"BILL-BENCH-{1000 + sequence}.pdf"
        if generated.resolve() != target.resolve():
            generated.replace(target)
        new_paths.add(target.resolve())
        relative = str(target.relative_to(APPROACH_ROOT)).replace("\\", "/")
        claim_id = save_claim(claim, user_id=(sequence - 1) % 4 + 1, is_mock=1,
                              billing_pdf_path=relative, agentic_audit=result["agentic"])
        for name, output in {**result["ml"], **result["dl"], "AgentK": result["agentic_result"]}.items():
            save_evaluation(claim_id, name, output["probability"], output["prediction"],
                            output.get("threshold", .5), output["latency_ms"])
        # Existing numeric ledger stores the policy referral flag as 0/1;
        # this is not a calibrated posterior or an LLM probability.
        policy = result["decision_result"]
        save_evaluation(claim_id, "DecisionRulesReferral", float(policy["prediction"]),
                        policy["prediction"], .5, policy["latency_ms"])
        save_adjudication_audit(claim_id, result["decision"], xai_data=result["xai"])
        verdict = result["decision"]["verdict"]
        verdicts[verdict] = verdicts.get(verdict, 0) + 1
        if sequence % 10 == 0:
            logger.info("[%03d/100] ref=%s models=11 agentic=measured decision=local-rules",
                        sequence, claim["claim_reference"])
    # Delete only obsolete generated files named by the previous core ledger.
    # Every resolved target must be directly inside this benchmark directory.
    for old in old_bills:
        path = Path(old)
        if not path.is_absolute():
            path = APPROACH_ROOT / path
        path = path.resolve()
        if (path.parent == BILLS_DIR.resolve() and path not in new_paths
                and path.name.startswith(("BILL_BENCH-", "BILL-BENCH-")) and path.is_file()):
            path.unlink()
    with get_connection() as conn:
        counts = dict(conn.execute("SELECT ground_truth_label,COUNT(*) FROM claims WHERE is_mock_sample=1 GROUP BY ground_truth_label"))
        inference_count = conn.execute("SELECT COUNT(*) FROM evaluations e JOIN claims c ON c.id=e.claim_id WHERE c.is_mock_sample=1").fetchone()[0]
        audit_count = conn.execute("SELECT COUNT(*) FROM adjudication_audits a JOIN claims c ON c.id=a.claim_id WHERE c.is_mock_sample=1").fetchone()[0]
    assert counts == {0: 50, 1: 50}, counts
    assert inference_count == 1300, inference_count
    assert audit_count == 100, audit_count
    assert len(list(BILLS_DIR.glob("BILL-BENCH-*.pdf"))) == 100
    summary = {"core_cases": 100, "legitimate": 50, "fraud": 50,
               "measured_evaluations": inference_count, "audits": audit_count,
               "billing_pdfs": 100, "decision_mode": "local rules; zero cloud calls",
               "verdict_counts": verdicts, "extra_cohort": "preserved separately",
               "caveat": "Balanced empirical demonstration; not independent real-world validation"}
    (APPROACH_ROOT / "evaluation" / "seed_verification.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    seed_database()
