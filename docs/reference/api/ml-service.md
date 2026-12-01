---
title: "API Reference: Python ML Inference Microservice"
description: "Complete route, schema, and validation contract for the FastAPI ML and Deep Learning Inference Microservice (:8000)."
quadrant: reference
audience: [api-consumer, ml-engineer, data-scientist, developer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["ml-service/app/main.py", "ml-service/app/schemas/claims.py", "ml-service/app/api/predictions.py"]
---

# API Reference: Python ML Inference Microservice (Port 8000)

**Base URL:** `http://127.0.0.1:8000`  
**Protocol:** HTTP/1.1 REST / JSON (OpenAPI 3.1)  
**Implementation:** `ml-service/app/main.py`  
**Framework:** Python 3.10+ / FastAPI 0.115+ / Uvicorn  
**Validation Policy:** Strict Pydantic V2 (`extra="forbid"`, `allow_inf_nan=False`). Invalid inputs and non-finite numbers return HTTP 422 without echoing submitted patient data.

---

## 1. Microservice Ingress & Feature Pipeline (ASCII View)

```
===================================================================================================================
                                      ML MICROSERVICE INGRESS PIPELINE (ASCII)
===================================================================================================================

 [ Gateway / Caller ]
         │
         │ HTTP POST /predict/dl?model=TabTransformer
         │ Payload: JSON Object (ClaimInput)
         ▼
 +─────────────────────────────────────────────────────────────────────────────────────────────+
 |                              FASTAPI INGRESS & SCHEMA GUARD                                 |
 |                                                                                             |
 |  1. Pydantic V2 Parse (extra="forbid", allow_inf_nan=False)                                 |
 |     * Rejects NaN, Infinity, or extra undeclared keys -> HTTP 422                           |
 |  2. Target Leakage Quarantine:                                                              |
 |     * Strips ClaimStatus (Approved/Denied/Pending)                                          |
 |     * Strips ClaimID, PatientID, ProviderID                                                 |
 +──────────────────────────────────────────────┬──────────────────────────────────────────────+
                                                │
                                                ▼
 +─────────────────────────────────────────────────────────────────────────────────────────────+
 |                              TENSOR FEATURE TRANSFORMATION PIPELINE                         |
 |                                                                                             |
 |  * Decompose ClaimDate -> ClaimYear, ClaimMonth, ClaimDayOfWeek                             |
 |  * Standardize 7 Continuous Features via fitted StandardScaler: z = (x - mu) / sigma        |
 |  * One-Hot Encode 6 Categorical Nominal Features -> 22 Binary Indicators                    |
 |  * Assemble PyTorch Float32 Tensor of shape (1, 29)                                         |
 +──────────────────────────────────────────────┬──────────────────────────────────────────────+
                                                │
                                                ▼
 +─────────────────────────────────────────────────────────────────────────────────────────────+
 |                                  MODEL DISPATCH & INFERENCE                                 |
 |                                                                                             |
 |  Branch A: Classical ML Estimators         Branch B: Supervised Deep Neural Networks        |
 |  * XGBoost (scale_pos_weight = 15.67)      * TabTransformer (Self-Attention Embeddings)     |
 |  * Random Forest (B=300, Balanced)         * CNN1D (Tabular Spatial Convolutions)           |
 |  * HistGradientBoosting                    * ResidualMLP (Skip Additions)                   |
 |  * DenseMLP & SVM                          * PyTorch Baseline MLP                           |
 |                                            * Autoencoder (Reconstruction Anomaly Detector)  |
 +──────────────────────────────────────────────┬──────────────────────────────────────────────+
                                                │
                                                ▼
 +─────────────────────────────────────────────────────────────────────────────────────────────+
 |                               EMITTED PREDICTION RESPONSE (JSON)                            |
 |                                                                                             |
 |  { "model_name": "TabTransformer", "prediction": "Fraud", "fraud_score": 0.9091, ... }      |
 +─────────────────────────────────────────────────────────────────────────────────────────────+
===================================================================================================================
```

---

## 2. ML Microservice Capabilities Mindmap

```mermaid
mindmap
  root((ML Microservice))
    ::icon(fa fa-brain)
    FastAPI Framework
      OpenAPI 3.1 Documentation (/docs)
      Trace ID Middleware (x-request-id)
      Sanitized Validation Handler (HTTP 422)
    Input Safety & Leakage Firewall
      Pydantic V2 extra="forbid"
      allow_inf_nan=False
      Explicit Whitelist of 11 Intake Attributes
      Exclusion of Post-Adjudication ClaimStatus
    Model Checkpoints
      Classical Scikit-learn Joblib
        XGBoost Champion (F1 = 0.9877)
        Random Forest (F1 = 0.9756)
        HistGradientBoosting, SVM, DenseMLP
      PyTorch Tabular Tensors
        TabTransformer Self-Attention (F1 = 0.9091)
        CNN1D Tabular Sequence (F1 = 0.9091)
        ResidualMLP (F1 = 0.8889)
        Autoencoder Reconstruction Anomaly
```

---

## 3. Endpoints Specification

### 3.1 Health Check: `GET /health`

Returns the operational status of the ML inference worker.

- **Operation ID:** `health_check`
- **Auth Required:** None

#### Response `200 OK`
```json
{
  "status": "healthy"
}
```

---

### 3.2 Deep Learning Prediction: `POST /predict/dl`

Executes synchronous inference on PyTorch neural network checkpoints.

- **Operation ID:** `predict_dl_endpoint`
- **Query Parameter:** `model` (`TabTransformer`, `CNN1D`, `ResidualMLP`, `MLP`, `Autoencoder`). Default: `TabTransformer`.

#### Request Body (`ClaimInput`)

```json
{
  "ClaimAmount": 8750.50,
  "ClaimDate": "2024-03-21",
  "PatientAge": 58,
  "PatientGender": "M",
  "ProviderSpecialty": "Orthopedics",
  "PatientIncome": 34000.0,
  "PatientMaritalStatus": "Single",
  "PatientEmploymentStatus": "Employed",
  "ClaimType": "Inpatient",
  "ClaimSubmissionMethod": "Paper",
  "Cluster": 2
}
```

#### Response `200 OK` (`PredictionResponse`)

```json
{
  "model_name": "TabTransformer",
  "model_version": "1.0.0",
  "prediction": "Fraud",
  "fraud_score": 0.9091,
  "score_is_calibrated": false,
  "feature_count": 29,
  "feature_contract": "29-feature-leak-free-contract",
  "consumed_input_fields": [
    "ClaimAmount", "ClaimDate", "PatientAge", "PatientGender",
    "ProviderSpecialty", "PatientIncome", "PatientMaritalStatus",
    "PatientEmploymentStatus", "ClaimType", "ClaimSubmissionMethod", "Cluster"
  ],
  "excluded_input_fields": [
    "ClaimID", "PatientID", "ProviderID", "DiagnosisCode",
    "ProcedureCode", "ClaimStatus", "ProviderLocation"
  ],
  "score_kind": "uncalibrated classifier score",
  "reconstruction_error": null
}
```

---

### 3.3 Classical ML Prediction: `POST /predict/ml`

Executes inference using scikit-learn / XGBoost tabular estimators.

- **Operation ID:** `predict_ml_endpoint`
- **Query Parameter:** `model` (`XGBoost`, `RandomForest`, `HistGradientBoosting`, `DenseMLP`, `SVM`, `LogisticRegression`). Default: `RandomForest`.

---

## 4. Implementation Code Snippets (`ml-service/app/main.py`)

### Sanitized Validation Exception Handler

```python
# ml-service/app/main.py (Production Implementation)
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI(title="Health Fraud ML Service", version="0.1.0")

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Reject invalid inputs without echoing sensitive patient data or non-finite values.

    Pydantic's raw errors include the rejected input. Apart from exposing intake
    data, NaN/Infinity in that field cannot be encoded as standards-compliant
    JSON and would turn an intended 422 rejection into an unhandled 500 server error.
    """
    errors = [
        {"type": item["type"], "loc": list(item["loc"]), "msg": item["msg"]}
        for item in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})
```

**Evidence:** `ml-service/app/main.py`, `ml-service/app/schemas/claims.py`, `ml-service/app/api/predictions.py`
