---
title: "Tutorial: Building an End-to-End Feature in the Fraud Platform"
description: Step-by-step walkthrough of extending the platform with a new clinical validation rule across microservices.
quadrant: tutorial
audience: [developer, contributor]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/app/api/predict.py", "frontend/src/App.tsx"]
---

# Building an End-to-End Feature Across the Multi-Tier Stack

In this tutorial, you will add a new clinical heuristic rule to the Agentic microservice, expose its risk metrics through the Node API gateway, and verify that the React frontend renders the new finding.

**Estimated Time:** 15 minutes.

---

## Before You Start

- Complete [Getting Started](getting-started.md).
- Have your editor open in the project root directory.

---

## Step 1: Add the Rule in the Agentic Microservice

Open `Approach-3-Agentic-AI/app/api/predict.py` and locate `_evaluate_clinical_rules`.

Add a new high-severity rule detecting unusually high dental or outpatient claims:

```python
# Rule: OUTPATIENT_BILLING_SURGE
if input_data.claim_type == "Outpatient" and amount >= 7500.0:
    high_hits += 1
    findings.append({
        "rule": "OUTPATIENT_BILLING_SURGE",
        "severity": "HIGH",
        "detail": f"Outpatient claim (${amount:,.2f}) exceeds outpatient threshold ($7,500.00)."
    })
```

---

## Step 2: Verify the Backend Agentic Microservice

Restart the Agentic microservice or test the endpoint via curl:

```powershell
curl -X POST "http://127.0.0.1:8020/agentic/predict/" `
  -H "Content-Type: application/json" `
  -d '{
    "claim_amount": 8200.0,
    "patient_age": 45,
    "patient_income": 60000.0,
    "claim_type": "Outpatient",
    "provider_specialty": "General Practice",
    "submission_method": "Online"
  }'
```

**Expected Response:**
```json
{
  "prediction": "Fraud",
  "fraud_score": 0.33,
  "model_name": "Approach3-RuleAgentChain",
  "audit_trail": [
    ...
  ]
}
```
The audit trail includes the new `OUTPATIENT_BILLING_SURGE` rule finding!

---

## Step 3: Test Gateway Routing

Call the Express API gateway to confirm proxy forwarding:

```powershell
curl -X POST "http://127.0.0.1:3000/agentic/predict" `
  -H "Content-Type: application/json" `
  -d '{
    "claim_amount": 8200.0,
    "patient_age": 45,
    "patient_income": 60000.0,
    "claim_type": "Outpatient",
    "provider_specialty": "General Practice",
    "submission_method": "Online"
  }'
```

The gateway receives the payload, logs the transaction, and returns the enriched audit response.

---

## Step 4: Run the Complete Browser Verification

Execute the Playwright automated suite to guarantee zero regressions across all 9 tabs:

```powershell
python Approch-1/scripts/browser_verify_complete_suite.py
```

**Expected Output:**
```text
PASS: Zero console errors recorded across all 9 tabs!
ALL TESTS PASSED! BROWSER EVIDENCE CAPTURED SUCCESSFULLY.
```

---

## What You Built

You executed a clean, full-stack enhancement:
1. Implemented a deterministic clinical rule in Python with additive scoring.
2. Verified proxy transmission through the Node.js Express API Gateway.
3. Verified end-to-end integration without breaking existing frontend interfaces.

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `backend/node-api/src/server.ts`, `Approch-1/scripts/browser_verify_complete_suite.py`
