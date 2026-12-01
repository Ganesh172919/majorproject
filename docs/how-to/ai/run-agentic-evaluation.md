---
title: "How to Run Agentic Cohort Evaluations"
description: Execute and evaluate the 100 benchmark test cases using Agent K and the deterministic 6-agent chain.
quadrant: how-to
audience: [developer, ai-engineer, auditor]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json", "Approch-1/scripts/browser_verify_complete_suite.py"]
---

# How to Run Agentic Cohort Evaluations

Use this guide to evaluate the 100 benchmark test cases and synthetic hospital billing records against the Agentic AI forensic pipeline.

---

## 1. Overview of Benchmark Cohorts

The system validates Agentic adjudication across two distinct cohorts:
1. **Indian Synthetic Benchmark ($N = 50$):** 25 legitimate, 25 fraud claims paired with synthetic PDF hospital invoices.
2. **Mock Validation Cohort ($N = 100$):** 50 legitimate, 50 fraud claims evaluated by the live 7-tool consensus orchestrator.

---

## 2. Running Cohort Evaluation from the Dashboard

1. Navigate to the **Research & Viva** tab in the React dashboard: [http://127.0.0.1:5173/?tab=research](http://127.0.0.1:5173/?tab=research).
2. Click on the sub-tab **Live Batch Portfolio Triage**.
3. Click the button **Evaluate Portfolio**.
4. The dashboard submits the batch request to `/api/batch/evaluate` on Port `:8001`.
5. **Verify:** A comprehensive results table appears displaying per-claim verdicts, fraud probabilities, and specialty risk classifications.

---

## 3. Running Standalone Evaluation via Python

Execute the cohort evaluation script directly from PowerShell:

```powershell
python -c "
import json, pathlib
metrics_path = pathlib.Path('Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json')
data = json.loads(metrics_path.read_text())
print('Approach:', data['approach'])
print('Author:', data['lead_author'])
for name, cohort in data['cohorts'].items():
    print(f'\nCohort: {name}')
    print('Claims count:', cohort['n_claims'])
    if 'stored_agentic_audit' in cohort:
        audit = cohort['stored_agentic_audit']
        print(f'Accuracy: {audit[\"accuracy\"]*100:.1f}%, F1: {audit[\"f1\"]:.4f}')
"
```

**Expected Output:**
```text
Approach: Approach 3: Autonomous Agentic AI Investigation & Decision Triage
Author: B. Varshith (23BDS011)

Cohort: indian_synthetic_benchmark
Claims count: 50
Accuracy: 100.0%, F1: 1.0000

Cohort: mock_validation_cohort
Claims count: 100
```

**Evidence:** `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`, `Approch-1/database/claims_decision.db`
