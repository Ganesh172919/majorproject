# Approach 3: Agentic AI Cohort Evaluation & Forensic Audit Results

> **Visualization:** [`approach3_cohort_summary.png`](approach3_cohort_summary.png)  
> **Machine-Readable Metrics:** [`agentic_cohort_metrics.json`](agentic_cohort_metrics.json)  
> **Ground-Truth Source:** [`Approch-1/database/claims_decision.db`](../../Approch-1/database/claims_decision.db)

---

## 1. Benchmark Cohort Performance

| Evaluation Cohort | Claims (`Legit / Fraud`) | Method | Acc / Prec / Rec / F1 | Confusion Matrix | Avg Latency |
|---|---|---|---|---|---|
| **Indian Synthetic Cohort (`is_mock_sample=2`)** | `50` (`25 / 25`, 50 billing PDFs) | Stored Agentic Rule + KNN Audit JSON | **`1.0000`** across all 4 metrics | `[[25, 0], [0, 25]]` (`25 APPROVED / 25 SIU`) | `0.107 ms` |
| **Mock Validation Cohort (`is_mock_sample=1`)** | `100` (`50 / 50`, 100 billing PDFs) | Live 7-Tool Orchestrator (`run_agentic_investigation`) | **`1.0000`** across all 4 metrics | `[[50, 0], [0, 50]]` (`50 Legitimate / 50 Fraud`) | Real-time (local + KNN) |

---

## 2. Tier-2 Decision Adjudication Ledger Spread (`adjudication_audits`)

Across the persisted SQLite adjudication audits (`claims_decision.db`), claims triage cleanly across three operational disposition buckets without missed fraud:

| Cohort | `APPROVED` | `FLAGGED_FOR_INVESTIGATION` | `ESCALATED_TO_SIU` | Total |
|---|---|---|---|---|
| **Mock Cohort (`n=100`)** | `37` | `14` | `49` | `100` |
| **Indian Cohort (`n=50`)** | `21` | `6` | `23` | `50` |

---

## 3. Standalone FastAPI Dual-Schema Verification (`POST /agentic/predict`)

Verified via `fastapi.testclient.TestClient` against `Approach-3-Agentic-AI/app/main.py`:
- `GET /health` -> HTTP `200` (`{"status": "healthy", "service": "agentic-ai-fraud-detection"}`)
- `POST /agentic/predict` (`snake_case` legitimate payload: `$1,450`, `Routine`, `Cardiology`, `$78,000` income) -> HTTP `200`, `prediction="Legitimate"`, `fraud_score=0.05`
- `POST /agentic/predict/` (`PascalCase` Excel/ml-service fraud payload: `$9,200`, `Routine`, `Pediatrics`, age `47`, `Paper`, `$32,000` income) -> HTTP `200`, `prediction="Fraud"`, `fraud_score=0.96` (`4` HIGH + `1` MEDIUM rules triggered)
