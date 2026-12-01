#!/usr/bin/env python3
"""
Standalone Unified E2E Test Runner for Health Insurance Fraud Intelligence Platform.
Executes 4-tier requirements-driven test suites and generates tabular & JSON reports.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
import unittest
from typing import Dict, List, Any, Optional

# Enforce bounded CPU threading across all OpenMP and BLAS backends on startup
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
os.environ["OPENBLAS_NUM_THREADS"] = "2"
os.environ["VECLIB_MAXIMUM_THREADS"] = "2"
os.environ["NUMEXPR_NUM_THREADS"] = "2"

try:
    import torch
    torch.set_num_threads(2)
except ImportError:
    pass

# Ensure project paths are in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
APPROACH1_ROOT = PROJECT_ROOT / "Approch-1"
APPROACH2_ROOT = PROJECT_ROOT / "Approch-2-DL"
SUBMISSION_ROOT = PROJECT_ROOT / "submission"

for p in [str(PROJECT_ROOT), str(APPROACH1_ROOT), str(SUBMISSION_ROOT / "scripts")]:
    if p not in sys.path:
        sys.path.insert(0, p)

TIER_CONFIG = {
    1: {
        "name": "Tier 1: Feature Coverage",
        "module": "tests.e2e.test_tier1_baseline",
        "class": "TestTier1Baseline",
        "target": 75,
        "description": "Baseline nominal feature coverage across all 15 features",
    },
    2: {
        "name": "Tier 2: Boundary & Corner Cases",
        "module": "tests.e2e.test_tier2_contracts",
        "class": "TestTier2Contracts",
        "target": 75,
        "description": "Boundary, adversarial, and edge case contract validation",
    },
    3: {
        "name": "Tier 3: Cross-Feature Interactions",
        "module": "tests.e2e.test_tier3_services",
        "class": "TestTier3Services",
        "target": 15,
        "description": "Cross-boundary service workflows and consensus integrations",
    },
    4: {
        "name": "Tier 4: Clinical Billing Scenarios",
        "module": "tests.e2e.test_tier4_fullstack",
        "class": "TestTier4Fullstack",
        "target": 8,
        "description": "Real-world hospital clinical fraud and legitimate controls",
    },
}


class DetailedTestResult(unittest.TestResult):
    """Custom TestResult collector tracking per-test metrics and status."""

    def __init__(self, verbose: bool = False):
        super().__init__()
        self.verbose = verbose
        self.test_records: List[Dict[str, Any]] = []
        self._current_start: float = 0.0

    def startTest(self, test: unittest.TestCase):
        super().startTest(test)
        self._current_start = time.perf_counter()
        if self.verbose:
            test_id = test.id().split(".")[-1]
            sys.stdout.write(f"  -> {test_id} ... ")
            sys.stdout.flush()

    def addSuccess(self, test: unittest.TestCase):
        super().addSuccess(test)
        duration = time.perf_counter() - self._current_start
        self._record(test, "PASS", duration)
        if self.verbose:
            sys.stdout.write(f"PASS ({duration*1000:.1f}ms)\n")

    def addFailure(self, test: unittest.TestCase, err):
        super().addFailure(test, err)
        duration = time.perf_counter() - self._current_start
        err_msg = self._format_error(err)
        self._record(test, "FAIL", duration, error=err_msg)
        if self.verbose:
            sys.stdout.write(f"FAIL ({duration*1000:.1f}ms)\n")

    def addError(self, test: unittest.TestCase, err):
        super().addError(test, err)
        duration = time.perf_counter() - self._current_start
        err_msg = self._format_error(err)
        self._record(test, "ERROR", duration, error=err_msg)
        if self.verbose:
            sys.stdout.write(f"ERROR ({duration*1000:.1f}ms)\n")

    def addSkip(self, test: unittest.TestCase, reason: str):
        super().addSkip(test, reason)
        duration = time.perf_counter() - self._current_start
        self._record(test, "SKIP", duration, reason=reason)
        if self.verbose:
            sys.stdout.write(f"SKIP ({reason})\n")

    def _record(self, test: unittest.TestCase, status: str, duration: float, error: str = "", reason: str = ""):
        parts = test.id().split(".")
        method_name = parts[-1]
        class_name = parts[-2] if len(parts) >= 2 else ""
        doc = getattr(getattr(test, method_name, None), "__doc__", "") or ""
        doc_first_line = doc.strip().splitlines()[0] if doc.strip() else ""
        self.test_records.append({
            "id": test.id(),
            "method": method_name,
            "class": class_name,
            "description": doc_first_line,
            "status": status,
            "duration_ms": round(duration * 1000, 2),
            "error": error,
            "reason": reason,
        })

    def _format_error(self, err) -> str:
        import traceback
        exctype, value, tb = err
        return "".join(traceback.format_exception(exctype, value, tb))


def run_tier(tier_num: int, verbose: bool = False, failfast: bool = False) -> tuple[DetailedTestResult, float]:
    """Load and execute tests for a single tier."""
    cfg = TIER_CONFIG[tier_num]
    loader = unittest.defaultTestLoader
    try:
        suite = loader.loadTestsFromName(f"{cfg['module']}.{cfg['class']}")
    except (ImportError, AttributeError) as exc:
        # Module or class not found
        result = DetailedTestResult(verbose=verbose)
        print(f"Error loading {cfg['name']}: {exc}")
        return result, 0.0

    result = DetailedTestResult(verbose=verbose)
    result.failfast = failfast
    start = time.perf_counter()
    suite.run(result)
    elapsed = time.perf_counter() - start
    return result, elapsed


def print_summary_table(tier_results: Dict[int, Dict[str, Any]], total_elapsed: float):
    """Render a clean ASCII summary table of test results."""
    col_w = [8, 36, 8, 10, 8, 8, 8, 12]
    header = [
        "Tier".ljust(col_w[0]),
        "Description".ljust(col_w[1]),
        "Target".rjust(col_w[2]),
        "Executed".rjust(col_w[3]),
        "Passed".rjust(col_w[4]),
        "Failed".rjust(col_w[5]),
        "Skipped".rjust(col_w[6]),
        "Duration".rjust(col_w[7]),
    ]
    sep = "=" * sum(col_w)
    line = "-" * sum(col_w)

    print("\n" + sep)
    print("HEALTH INSURANCE FRAUD INTELLIGENCE PLATFORM — E2E TEST REPORT")
    print(sep)
    print("".join(header))
    print(line)

    tot_target = 0
    tot_executed = 0
    tot_passed = 0
    tot_failed = 0
    tot_skipped = 0

    for t_num in sorted(tier_results.keys()):
        tr = tier_results[t_num]
        tot_target += tr["target"]
        tot_executed += tr["executed"]
        tot_passed += tr["passed"]
        tot_failed += tr["failed"]
        tot_skipped += tr["skipped"]

        row = [
            f"Tier {t_num}".ljust(col_w[0]),
            tr["name"][:col_w[1]].ljust(col_w[1]),
            str(tr["target"]).rjust(col_w[2]),
            str(tr["executed"]).rjust(col_w[3]),
            str(tr["passed"]).rjust(col_w[4]),
            str(tr["failed"]).rjust(col_w[5]),
            str(tr["skipped"]).rjust(col_w[6]),
            f"{tr['duration_s']:.2f}s".rjust(col_w[7]),
        ]
        print("".join(row))

    print(line)
    total_row = [
        "TOTAL".ljust(col_w[0]),
        "All Executed Tiers".ljust(col_w[1]),
        str(tot_target).rjust(col_w[2]),
        str(tot_executed).rjust(col_w[3]),
        str(tot_passed).rjust(col_w[4]),
        str(tot_failed).rjust(col_w[5]),
        str(tot_skipped).rjust(col_w[6]),
        f"{total_elapsed:.2f}s".rjust(col_w[7]),
    ]
    print("".join(total_row))
    print(sep)


def main() -> int:
    parser = argparse.ArgumentParser(description="Health Insurance Fraud Platform E2E Test Runner")
    parser.add_argument("--tier", type=str, default="1,2,3,4",
                        help="Comma-separated tier numbers to execute (e.g., 1, 1,2, 1,2,3,4)")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Stream verbose per-test execution output")
    parser.add_argument("-f", "--fail-fast", action="store_true",
                        help="Abort test execution on first failure")
    parser.add_argument("--json", type=str, default=str(PROJECT_ROOT / "tests" / "e2e" / "test_results.json"),
                        help="Path to export machine-readable JSON report")
    args = parser.parse_args()

    # Parse requested tiers
    try:
        requested_tiers = [int(t.strip()) for t in args.tier.split(",") if t.strip()]
        for t in requested_tiers:
            if t not in TIER_CONFIG:
                raise ValueError(f"Invalid tier {t}. Allowed tiers: 1, 2, 3, 4.")
    except Exception as exc:
        print(f"Error parsing --tier: {exc}")
        return 2

    print(f"\n[E2E Runner] Initializing execution for Tier(s): {requested_tiers}")
    print(f"[E2E Runner] Runtime: Python {sys.version.split()[0]} on {sys.platform}")

    all_records: List[Dict[str, Any]] = []
    tier_summaries: Dict[int, Dict[str, Any]] = {}
    suite_start = time.perf_counter()

    for t_num in requested_tiers:
        cfg = TIER_CONFIG[t_num]
        print(f"\n--- Executing {cfg['name']} ({cfg['description']}) ---")
        res, elapsed = run_tier(t_num, verbose=args.verbose, failfast=args.fail_fast)
        executed = res.testsRun
        failed = len(res.failures) + len(res.errors)
        skipped = len(res.skipped)
        passed = executed - failed - skipped

        tier_summaries[t_num] = {
            "name": cfg["name"],
            "target": cfg["target"],
            "executed": executed,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "duration_s": round(elapsed, 3),
        }
        all_records.extend(res.test_records)
        print(f"  -> Finished {cfg['name']}: {passed}/{executed} passed in {elapsed:.2f}s")

        if args.fail_fast and failed > 0:
            print(f"\n[E2E Runner] Fail-fast active: aborting remaining tiers due to {failed} failure(s) in {cfg['name']}.")
            curr_idx = requested_tiers.index(t_num)
            for remaining_t in requested_tiers[curr_idx + 1:]:
                rem_cfg = TIER_CONFIG[remaining_t]
                tier_summaries[remaining_t] = {
                    "name": rem_cfg["name"],
                    "target": rem_cfg["target"],
                    "executed": 0,
                    "passed": 0,
                    "failed": 0,
                    "skipped": 0,
                    "duration_s": 0.0,
                    "status": "UNEXECUTED_FAIL_FAST",
                }
            break

    total_suite_elapsed = time.perf_counter() - suite_start
    print_summary_table(tier_summaries, total_suite_elapsed)

    # Check for failures and threshold compliance
    total_failures = sum(ts["failed"] for ts in tier_summaries.values())
    total_skipped = sum(ts["skipped"] for ts in tier_summaries.values())
    total_executed = sum(ts["executed"] for ts in tier_summaries.values())
    all_passed = (total_failures == 0 and total_skipped == 0)

    # Threshold checks
    threshold_met = True
    for t_num in requested_tiers:
        if tier_summaries[t_num]["executed"] < TIER_CONFIG[t_num]["target"]:
            print(f"[WARNING] Tier {t_num} executed count ({tier_summaries[t_num]['executed']}) below minimum target ({TIER_CONFIG[t_num]['target']})")
            threshold_met = False

    if set(requested_tiers) == {1, 2, 3, 4} and total_executed < 173:
        print(f"[WARNING] Total executed test count ({total_executed}) below requirement 173")
        threshold_met = False

    # Export JSON report
    json_data = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "suite_duration_s": round(total_suite_elapsed, 3),
        "total_executed": total_executed,
        "total_passed": sum(ts["passed"] for ts in tier_summaries.values()),
        "total_failed": total_failures,
        "total_skipped": sum(ts["skipped"] for ts in tier_summaries.values()),
        "threshold_met": threshold_met,
        "overall_status": "PASS" if (all_passed and threshold_met) else "FAIL",
        "tiers": tier_summaries,
        "tests": all_records,
    }
    try:
        json_path = Path(args.json)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(json_data, indent=2), encoding="utf-8")
        print(f"\n[E2E Runner] Machine-readable report saved to {json_path}")
    except Exception as exc:
        print(f"[E2E Runner] Failed saving JSON report: {exc}")

    if all_passed and threshold_met:
        print("\n[E2E Runner] SUCCESS: All test assertions passed and threshold criteria met.")
        return 0
    else:
        print("\n[E2E Runner] FAILURE: One or more test assertions failed or thresholds unmet.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
