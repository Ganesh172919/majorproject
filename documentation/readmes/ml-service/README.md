# Python Machine Learning Inference Microservice (`ml-service/`)

> **Service Type:** High-Performance Tabular Machine Learning & Deep Learning Inference Engine  
> **Framework:** FastAPI · Uvicorn · PyTorch 2.x · scikit-learn · XGBoost · Pydantic v2  
> **Default Port:** `8000` (Configured via Uvicorn CLI or environment variable)  
> **Runtime Environment:** `python` (verified on Python 3.15 global environment; dependencies in `ml-service/requirements.txt`)

---

## 1. Architectural Role and High-Throughput Design

The Python ML Inference Microservice executes matrix transformations, tree traversals, and neural forward passes across all 11 trained models (6 classical/tabular classifiers including `DenseMLP` in `Approch-1/models/`, and 5 PyTorch deep learning architectures in `Approch-2-DL/models/`). It enforces `allow_inf_nan=False` (`ClaimInput`), non-echoing `422` validation responses (`validation_error_handler`), and `score_kind` calibration metadata (`PredictionResponse`). It serves as the computational backend for the Node.js API Gateway and React Frontend.

```mermaid
flowchart TD
    Request["HTTP POST Request from Node Gateway (:3000)"]

    subgraph FastAPIServer [FastAPI Service @ Port 8000]
        Router["app/api/predictions.py"]
        Health["app/api/health.py"]
        SchemaValidator["app/schemas/claims.py (ClaimInput, extra='forbid')"]
    end

    subgraph CachingLayer [In-Memory Cache (LRU)]
        PrepCache["_load_preprocessor() (Approch-1 preprocessor.joblib)"]
        ClassicalCache["_load_model() (Approch-1/models/*.joblib)"]
        DLCache["CHECKPOINT_MAP (Approch-2-DL/models/*_best.pt)"]
    end

    subgraph Engines [Execution Engines]
        Sklearn["scikit-learn / XGBoost Prediction"]
        TorchSupervised["PyTorch Neural Forward Pass (torch.inference_mode)"]
        TorchAutoencoder["Autoencoder MSE Reconstruction vs. 0.1286"]
    end

    Request --> Router --> SchemaValidator
    SchemaValidator -->|Route: /predict/ml| ClassicalCache --> PrepCache --> Sklearn
    SchemaValidator -->|Route: /predict/dl| DLCache --> PrepCache
    DLCache -->|MLP, ResMLP, CNN1D, TabTransformer| TorchSupervised
    DLCache -->|Autoencoder| TorchAutoencoder
```

---

## 2. File-by-File Technical Directory Reference

### Core Application & Entry Files
- [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/main.py):
  - Initializes FastAPI application instance with title `"Health Fraud ML Service"` and version `"0.1.0"`.
  - Mounts `health_router` and `predictions_router`.
- [`app/api/health.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/health.py):
  - Exposes `GET /health`.
  - Returns `{"status": "ok"}` (`200 OK`) for load balancers, upstream Node API health checks, and container probes.
- [`app/api/predictions.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/predictions.py):
  - **Classical Endpoint (`POST /predict/ml`):** Accepts `ClaimInput` payload (`allow_inf_nan=False`) and query parameter `model` (default: `RandomForest`, choices: `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`). Delegates to `predict_classical()`.
  - **Deep Learning Endpoint (`POST /predict/dl`):** Accepts `ClaimInput` and query parameter `model` (default: `MLP`, choices: `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`). Delegates to `predict_dl()`.
  - **Default Endpoint (`POST /predict`):** Backward-compatible endpoint defaulting to Deep Learning `MLP`.
  - **Exception Mapping:** Maps `FileNotFoundError` $\rightarrow$ HTTP 503, `ValueError` $\rightarrow$ HTTP 422.
- [`app/schemas/claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py):
  - **`ClaimInput`:** Pydantic model enforcing `extra="forbid"`. Validates 11 required model features:
    - `ClaimAmount` ($\ge 0$), `ClaimDate` (date), `PatientAge` ($0 - 120$), `PatientGender` (`"F" | "M"`), `ProviderSpecialty` (5 literals), `PatientIncome` ($\ge 0$), `PatientMaritalStatus` (4 literals), `PatientEmploymentStatus` (4 literals), `ClaimType` (4 literals), `ClaimSubmissionMethod` (3 literals), `Cluster` ($0 - 3$).
    - Accepts 7 optional metadata fields: `ClaimID`, `PatientID`, `ProviderID`, `DiagnosisCode`, `ProcedureCode`, `ClaimStatus`, `ProviderLocation`.
  - **`PredictionResponse`:** Standardized output model containing `model_name`, `model_version`, `prediction` (`"Fraud"` | `"Legitimate"`), `fraud_score`, `score_is_calibrated`, `feature_count`, `feature_contract`, `consumed_input_fields`, and `excluded_input_fields`.

### Service Layer & Execution Logic (`app/services/`)
- [`app/services/classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py):
  - Manages inference across the 6 fitted classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP`).
  - Implements `@lru_cache(maxsize=1)` for `preprocessor.joblib` and `@lru_cache(maxsize=6)` for model files, returning `score_is_calibrated` and `score_kind` metadata.
  - Generates temporal predictors (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`) from `ClaimDate`.
  - Transforms DataFrame using Ganesh's fitted preprocessor.
  - Evaluates class probability via `predict_proba` or sigmoid margin mapping (`expit`).
- [`app/services/dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py):
  - Manages inference across all 5 PyTorch deep learning models.
  - Dynamically imports model architectures from `Approch-2-DL/scripts/`: `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`.
  - Transforms claims into 29-element dense `float32` tensors.
  - Executes forward pass under `torch.inference_mode()`.
  - For supervised models: applies `torch.sigmoid(logit).item()` and classifies `"Fraud"` when `score >= 0.5`.
  - For the Autoencoder: computes MSE reconstruction error via `model.reconstruction_error(feat_tensor)`:
    $$\text{MSE} = \frac{1}{29} \sum_{j=1}^{29} (x_j - \hat{x}_j)^2$$
    Flags claim as `"Fraud"` if $\text{MSE} \ge \text{threshold}$ (`0.1286` validation 95th percentile from checkpoint, fallback `0.1`), computes display score $\sigma\!\left(\frac{(\text{MSE} - \text{threshold}) \cdot 5}{\max(\text{threshold}, 10^{-8})}\right)$, and sets `score_is_calibrated = False`.
- [`app/services/mlp_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/mlp_service.py):
  - Dedicated legacy inference service for the baseline MLP model.
- [`smoke_test.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/smoke_test.py):
  - Automated smoke test sending real test claims to both classical and deep learning endpoints, verifying response formats and latency.

---

## 3. How to Run and Verify the Service

```powershell
# Navigate to project root
cd c:\Users\RAVIPRAKASH\mini-project

# Launch Uvicorn server
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir ml-service
```

### Run Smoke Test
```powershell
python ml-service\smoke_test.py
```

- **Interactive Swagger Docs:** `http://127.0.0.1:8000/docs`
- **ReDoc Interactive Reference:** `http://127.0.0.1:8000/redoc`

---

**Evidence (Verified 2026-11-11):** Inspected [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/main.py), [`app/api/predictions.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/predictions.py), [`app/schemas/claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py), [`app/services/classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py), and [`app/services/dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py).

---

<details>
<summary>Original Quickstart README (Preserved intact; updated with DenseMLP & strict validation above)</summary>

> **Superseded (verified 2026-11-11):** The updated microservice now also serves `DenseMLP` under `/predict/ml`, enforces `allow_inf_nan=False`, masks rejected payloads in `validation_error_handler`, and runs on the active Python interpreter from `c:\Users\RAVIPRAKASH\mini-project`.

# Python ML Service

FastAPI inference service for Mini-Project 2 supporting both Approach 1 (Classical ML) and Approach 2 (Deep Learning).

## Endpoints

```text
GET  /health
POST /predict/dl?model=<MLP|ResidualMLP|CNN1D|TabTransformer|Autoencoder>
POST /predict/ml?model=<RandomForest|XGBoost|GradientBoosting|SVM|LogisticRegression>
POST /predict  (defaults to DL MLP for backwards compatibility)
```

## Supported Models

- **Classical ML (`/predict/ml`):**
  - Uses Ganesh's frozen preprocessing pipeline from `Approch-1/data/processed/preprocessor.joblib`.
  - Loads models from `Approch-1/models/`: `RandomForest.joblib`, `XGBoost.joblib`, `GradientBoosting.joblib`, `SVM.joblib`, `LogisticRegression.joblib`.

- **Deep Learning (`/predict/dl`):**
  - Uses the frozen 29-feature contract and preprocessor.
  - Loads PyTorch models from `Approch-2-DL/models/`:
    - `MLP`: `mlp/mlp_best.pt`
    - `ResidualMLP`: `residualmlp/residualmlp_best.pt`
    - `CNN1D`: `cnn1d/cnn1d_best.pt`
    - `TabTransformer`: `tabtransformer/tabtransformer_best.pt`
    - `Autoencoder`: `autoencoder/autoencoder_best.pt` (anomaly detection via reconstruction error, threshold = 0.1286)

## How to Run

```powershell
cd E:\mini-project
.\Approch-2-DL\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir ml-service
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

</details>
