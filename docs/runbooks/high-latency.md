---
title: "Runbook: High Inference or Adjudication Latency"
description: Triage and mitigation steps when model predictions or LLM adjudication requests exceed latency bounds.
quadrant: runbook
audience: [operator]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
last_drill: 2026-11-11
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/routes/ml.ts", "Approch-1/webapp/app.py"]
---

# Runbook: High Inference or Adjudication Latency

**Severity:** SEV2 | **Alert Source:** Latency threshold exceeded (> 500 ms for ML, > 10,000 ms for LLM)

---

## 1. Summary and Impact
Adjudication requests take more than 10 seconds or ML predictions time out with HTTP 504. Adjusters experience loading spinners on the frontend dashboard.

---

## 2. Triage & Root Cause Identification

1. **Identify the Slow Route:**
   - If `/api/ml/predict` or `/api/dl/predict` is slow: High CPU utilization on local Python process.
   - If `/api/decision/custom` is slow: Upstream cloud LLM provider (OpenRouter / Gemini) experiencing throttling or network latency.

2. **Check System Resource Utilization:**
   ```powershell
   Get-Process python, node | Select-Object ProcessName, CPU, WorkingSet64
   ```

---

## 3. Mitigation

### If Cloud LLM is Stalled:
Force immediate fallback to local deterministic heuristics:
1. Temporarily comment out `OPENROUTER_API_KEY` in `.env`.
2. Adjudication immediately falls back to the **Deterministic Clinical Heuristic Engine**, dropping latency from 1,850 ms down to **0.4 ms**.

### If PyTorch CPU Inference is Contended:
Set thread bounds in your launch terminal:
```powershell
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
```

**Evidence:** `submission/START_DEMO.ps1`, `Approch-1/webapp/app.py`
