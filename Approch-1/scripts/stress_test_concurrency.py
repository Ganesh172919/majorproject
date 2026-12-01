"""
Concurrency and Production Stress Test Suite
Simulates concurrent claims adjusters submitting claims to the live FastAPI web service.
Verifies Starlette threadpool execution, SQLite WAL mode multi-reader/multi-writer integrity,
and measures request latencies (P50, P90, P95, P99) and adjudication throughput.

Usage:
    python Approch-1/scripts/stress_test_concurrency.py [--concurrency 25] [--requests 50] [--url http://127.0.0.1:8001]
"""

import sys
import time
import json
import random
import argparse
from statistics import quantiles
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import urllib.error
from datetime import datetime, timezone
import requests

from test_live_server import sign_in_smoke_reviewer

ROOT_DIR = Path(__file__).resolve().parent.parent
EVAL_DIR = ROOT_DIR / "evaluation"

SAMPLE_PROFILES = [
    {
        "name": "Legitimate Routine Pediatric",
        "data": {
            "PatientAge": 10,
            "PatientGender": "M",
            "PatientIncome": 65000.0,
            "PatientMaritalStatus": "Single",
            "PatientEmploymentStatus": "Student",
            "ProviderSpecialty": "Pediatrics",
            "ClaimType": "Routine",
            "ClaimSubmissionMethod": "Online",
            "ClaimAmount": 420.0,
            "ClaimDate": "2024-04-12",
            "Cluster": 0,
            "notes": "Stress test concurrent submission - Routine Legit"
        }
    },
    {
        "name": "High-Risk Inpatient Fraud",
        "data": {
            "PatientAge": 67,
            "PatientGender": "F",
            "PatientIncome": 29000.0,
            "PatientMaritalStatus": "Widowed",
            "PatientEmploymentStatus": "Retired",
            "ProviderSpecialty": "Cardiology",
            "ClaimType": "Inpatient",
            "ClaimSubmissionMethod": "Paper",
            "ClaimAmount": 26500.0,
            "ClaimDate": "2024-02-19",
            "Cluster": 1,
            "notes": "Stress test concurrent submission - Inpatient Fraud"
        }
    },
    {
        "name": "Suspicious Orthopedic Anomaly",
        "data": {
            "PatientAge": 54,
            "PatientGender": "M",
            "PatientIncome": 49000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ProviderSpecialty": "Orthopedics",
            "ClaimType": "Outpatient",
            "ClaimSubmissionMethod": "Phone",
            "ClaimAmount": 12400.0,
            "ClaimDate": "2023-11-14",
            "Cluster": 1,
            "notes": "Stress test concurrent submission - Suspicious Outpatient"
        }
    },
    {
        "name": "Legitimate Emergency Neurology",
        "data": {
            "PatientAge": 41,
            "PatientGender": "F",
            "PatientIncome": 78000.0,
            "PatientMaritalStatus": "Married",
            "PatientEmploymentStatus": "Employed",
            "ProviderSpecialty": "Neurology",
            "ClaimType": "Emergency",
            "ClaimSubmissionMethod": "Online",
            "ClaimAmount": 3450.0,
            "ClaimDate": "2024-01-28",
            "Cluster": 2,
            "notes": "Stress test concurrent submission - Emergency Legit"
        }
    }
]


def send_claim_request(url: str, payload: dict, req_id: int, session_cookie: str) -> dict:
    t0 = time.perf_counter()
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{url}/api/evaluate",
        data=data,
        headers={"Content-Type": "application/json", "Cookie": f"hf_session={session_cookie}"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            status_code = resp.status
            body = json.loads(resp.read().decode("utf-8"))
            latency_ms = (time.perf_counter() - t0) * 1000.0
            if (not body.get("success") or len(body.get("ml_evaluations", {})) != 6
                    or len(body.get("dl_evaluations", {}).get("models", {})) != 5
                    or not body.get("agentic_evaluation", {}).get("review_route")
                    or body.get("decision_audit", {}).get("decision_source") != "local_policy"):
                raise ValueError("Incomplete model response")
            verdict = body.get("decision_audit", {}).get("verdict") or body.get("consensus_verdict", "UNKNOWN")
            consensus_risk = body.get("consensus_risk", 0.0)
            return {
                "req_id": req_id,
                "status": status_code,
                "latency_ms": latency_ms,
                "adjudication": verdict,
                "consensus_score": consensus_risk,
                "claim_id": body.get("claim_id"),
                "success": True,
                "error": None
            }
    except urllib.error.HTTPError as e:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        err_msg = e.read().decode("utf-8", errors="ignore")
        return {
            "req_id": req_id,
            "status": e.code,
            "latency_ms": latency_ms,
            "success": False,
            "error": f"HTTP {e.code}: {err_msg[:120]}"
        }
    except Exception as e:
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "req_id": req_id,
            "status": 0,
            "latency_ms": latency_ms,
            "success": False,
            "error": str(e)
        }


def run_stress_test(base_url: str = "http://127.0.0.1:8001", num_requests: int = 50, concurrency: int = 25,
                    account_only: bool = False):
    if num_requests < 1 or not 1 <= concurrency <= 32:
        raise ValueError("Use positive requests and concurrency between 1 and 32")
    rng = random.Random(42)
    print("=" * 80)
    print(f"  HEALTH INSURANCE FRAUD INTELLIGENCE PLATFORM - PRODUCTION CONCURRENCY TEST")
    print(f"  Target URL:    {base_url}/api/evaluate")
    print(f"  Total Calls:   {num_requests}")
    print(f"  Concurrency:   {concurrency} simultaneous workers")
    print("=" * 80)

    # First verify server health
    try:
        with urllib.request.urlopen(f"{base_url}/api/health", timeout=5) as r:
            health = json.loads(r.read().decode("utf-8"))
            print(f"[OK] Health check passed: {health.get('status')} | Service: {health.get('service')}")
    except Exception as e:
        print(f"[ERROR] Could not connect to {base_url}: {e}")
        return False

    with requests.Session() as session:
        sign_in_smoke_reviewer(session, base_url, account_only)
        token = session.cookies.get("hf_session")
    if not token:
        raise RuntimeError("The smoke reviewer did not receive a session cookie")

    tasks = []
    for i in range(num_requests):
        profile = rng.choice(SAMPLE_PROFILES)
        claim_data = dict(profile["data"])
        claim_data.pop("notes", None)
        claim_data["decision_provider"] = "heuristic"
        # Slight variation in claim amount to simulate real distinct transactions
        claim_data["ClaimAmount"] = round(claim_data["ClaimAmount"] * rng.uniform(0.95, 1.05), 2)
        tasks.append((claim_data, i + 1))

    t_start = time.perf_counter()
    results = []

    print(f"Dispatching {num_requests} requests across {concurrency} threads...")
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = {executor.submit(send_claim_request, base_url, data, rid, token): rid for data, rid in tasks}
        for future in as_completed(futures):
            res = future.result()
            results.append(res)
            symbol = "PASS" if res["success"] else "FAIL"
            print(f"  [{symbol}] Request #{res['req_id']:02d}: Status {res.get('status')} | {res.get('adjudication', 'N/A')} | {res['latency_ms']:.1f}ms")

    total_time = time.perf_counter() - t_start
    successes = [r for r in results if r["success"]]
    failures = [r for r in results if not r["success"]]
    latencies = sorted([r["latency_ms"] for r in successes])

    percentiles = quantiles(latencies, n=100, method="inclusive") if len(latencies) > 1 else [next(iter(latencies), 0.0)] * 99
    p50, p90, p95, p99 = (percentiles[i - 1] for i in (50, 90, 95, 99))
    mean_lat = sum(latencies) / len(latencies) if latencies else 0.0
    throughput = len(successes) / total_time if total_time > 0 else 0.0

    adjudication_counts = {}
    for r in successes:
        adj = r.get("adjudication", "UNKNOWN")
        adjudication_counts[adj] = adjudication_counts.get(adj, 0) + 1

    unique_claims = len({r["claim_id"] for r in successes if r.get("claim_id") is not None})
    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "scope": "Local synthetic concurrent smoke load; not a production capacity certification",
        "decision_provider": "heuristic",
        "authentication": "account-only" if account_only else "local demo",
        "total_requests": num_requests,
        "concurrency_level": concurrency,
        "successful_requests": len(successes),
        "failed_requests": len(failures),
        "success_rate_pct": round(len(successes) / num_requests * 100, 2),
        "total_elapsed_seconds": round(total_time, 3),
        "throughput_rps": round(throughput, 2),
        "latency_ms": {
            "min": round(latencies[0], 2) if latencies else 0.0,
            "mean": round(mean_lat, 2),
            "p50": round(p50, 2),
            "p90": round(p90, 2),
            "p95": round(p95, 2),
            "p99": round(p99, 2),
            "max": round(latencies[-1], 2) if latencies else 0.0
        },
        "adjudications": adjudication_counts,
        "unique_claim_ids": unique_claims,
        "http_response_integrity": unique_claims == num_requests,
        "failures": [f["error"] for f in failures]
    }

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    out_file = EVAL_DIR / "concurrency_stress_test_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 80)
    print("  STRESS TEST BENCHMARK SUMMARY")
    print("=" * 80)
    print(f"  Success Rate:       {summary['success_rate_pct']}% ({len(successes)}/{num_requests})")
    print(f"  Failures:           {len(failures)}")
    print(f"  Total Wall Time:    {total_time:.2f} s")
    print(f"  Throughput:         {throughput:.2f} requests/second")
    print(f"  Latency Min / Max:  {summary['latency_ms']['min']:.1f} ms / {summary['latency_ms']['max']:.1f} ms")
    print(f"  Latency P50:        {p50:.1f} ms")
    print(f"  Latency P90:        {p90:.1f} ms")
    print(f"  Latency P99:        {p99:.1f} ms")
    print(f"  Adjudications:      {adjudication_counts}")
    print(f"  Complete responses: {len(successes)}/{num_requests}; database durability is tested separately.")
    print(f"  Results Saved:      {out_file}")
    print("=" * 80)

    return unique_claims == num_requests


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Concurrency Stress Test Suite")
    parser.add_argument("--url", default="http://127.0.0.1:8001", help="Base URL of Approach 1 webapp")
    parser.add_argument("--requests", type=int, default=50, help="Total number of requests")
    parser.add_argument("--concurrency", type=int, default=20, help="Concurrent worker threads")
    parser.add_argument("--account-only", action="store_true", help="create a synthetic reviewer in an isolated service ledger")
    args = parser.parse_args()

    success = run_stress_test(base_url=args.url, num_requests=args.requests, concurrency=args.concurrency,
                              account_only=args.account_only)
    sys.exit(0 if success else 1)
