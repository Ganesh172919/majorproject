---
title: "API Reference: Submission Standalone Laboratory (:8080)"
description: "Endpoints of the zero-dependency standalone laboratory served at port 8080 for offline viva evaluation."
quadrant: reference
audience: [evaluator, operator, developer]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["submission/scripts/serve.py", "submission/scripts/common.py"]
---

# API Reference: Submission Standalone Laboratory (:8080)

Base URL: `http://127.0.0.1:8080`  
Implementation: `submission/scripts/serve.py`  
Framework: FastAPI + StaticFiles  
Port: `:8080`  
Role: Offline evaluation portal serving both static deliverables and local inference across 8 models (5 Classical + 3 Neural) in both `intake` and `baseline` scenarios.

---

## 1. GET /api/health

Returns the operational health status and available model registry.

**Operation ID:** `health`  
**Authentication:** None (Local Loopback)  
**Rate Limit:** None  

### Request

```bash
curl --fail "http://127.0.0.1:8080/api/health"
```

### Response `200 OK`

```json
{
  "status": "ok",
  "approaches": [1, 2],
  "models": [
    "LogisticRegression",
    "RandomForest",
    "XGBoost",
    "SVM",
    "GradientBoosting",
    "MLP",
    "ResidualMLP",
    "CNN1D"
  ]
}
```

---

## 2. POST /api/predict

Evaluates a single healthcare claim against a specified model checkpoint and scenario regime.

**Operation ID:** `predict`  
**Authentication:** None  
**Rate Limit:** None  
**Idempotent:** Yes  

### Request Parameters / Body

| Field | Type | Required | Constraints | Description |
|---|---|---|---|---|
| `scenario` | string | Optional | `'intake'` \| `'baseline'` | Regime selection. Defaults to `'intake'`. |
| `model` | string | Optional | `'LogisticRegression'` \| `'RandomForest'` \| `'XGBoost'` \| `'SVM'` \| `'GradientBoosting'` \| `'MLP'` \| `'ResidualMLP'` \| `'CNN1D'` | Model architecture to evaluate. |
| `policy` | string | Optional | `'validation_f1'` \| `'default'` | Threshold selection policy. `'validation_f1'` uses tuned threshold; `'default'` uses 0.50. |
| `claim` | object | Required | See Claim schema below | The claim features to evaluate. |

#### Claim Schema (`Claim`)

Enforces `extra="forbid"`, `allow_inf_nan=False`.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `ClaimAmount` | float | $\ge 0$ | Total claim amount in USD |
| `ClaimDate` | string | YYYY-MM-DD | Date of claim intake |
| `PatientAge` | integer | $0 \le \text{age} \le 120$ | Patient age in years |
| `PatientIncome` | float | $\ge 0$ | Patient annual income in USD |
| `PatientGender` | string | `'F'` \| `'M'` | Patient biological sex |
| `ProviderSpecialty` | string | `'Cardiology'` \| `'General Practice'` \| `'Neurology'` \| `'Orthopedics'` \| `'Pediatrics'` | Billing specialty |
| `PatientMaritalStatus` | string | `'Divorced'` \| `'Married'` \| `'Single'` \| `'Widowed'` | Marital status |
| `PatientEmploymentStatus` | string | `'Employed'` \| `'Retired'` \| `'Student'` \| `'Unemployed'` | Employment status |
| `ClaimType` | string | `'Emergency'` \| `'Inpatient'` \| `'Outpatient'` \| `'Routine'` | Setting of care |
| `ClaimSubmissionMethod` | string | `'Online'` \| `'Paper'` \| `'Phone'` | Transmission method |
| `Cluster` | integer \| null | $0 \le c \le 3$ | Cohort cluster. **Must be omitted in `intake` regime**; **Required in `baseline` regime**. |

### Request Example (Intake Regime)

```bash
curl --fail --request POST "http://127.0.0.1:8080/api/predict" \
  --header "Content-Type: application/json" \
  --data '{
    "scenario": "intake",
    "model": "XGBoost",
    "policy": "validation_f1",
    "claim": {
      "ClaimAmount": 7450.00,
      "ClaimDate": "2024-03-15",
      "PatientAge": 48,
      "PatientIncome": 32000.00,
      "PatientGender": "M",
      "ProviderSpecialty": "Cardiology",
      "PatientMaritalStatus": "Married",
      "PatientEmploymentStatus": "Employed",
      "ClaimType": "Routine",
      "ClaimSubmissionMethod": "Online"
    }
  }'
```

### Response `200 OK`

```json
{
  "model": "XGBoost",
  "scenario": "intake",
  "score": 0.8924,
  "threshold": 0.50,
  "flag_for_review": true,
  "score_is_calibrated": false,
  "feature_count": 28
}
```

### Error Responses

- `422 Unprocessable Entity`: Triggered if `Cluster` is supplied in `intake` scenario ("Intake excludes Cluster. Omit this field.") or missing in `baseline` scenario ("Baseline requires Cluster.").
- `422 Unprocessable Entity`: Schema validation error if unexpected extra fields are provided or numeric bounds are violated.

**Evidence:** `submission/scripts/serve.py`, `submission/scripts/common.py`
