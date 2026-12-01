# Machine Learning Inference Microservice (FastAPI + PyTorch)

## 1. Architectural Role and Responsibilities

The Python ML Inference Microservice is the high-performance computation engine of the platform.
- **Technology Stack:** Python 3.15 (global configured runtime; compatible with Python 3.11+), FastAPI, Uvicorn, PyTorch, scikit-learn, XGBoost, joblib, Pydantic v2
- **Working Directory:** `ml-service/`
- **Default Port:** `8000`
- **Python Environment:** System/configured Python interpreter (`python`; `ml-service/requirements.txt`)

```mermaid
flowchart TD
    Request["Incoming HTTP POST Request (:8000)"]

    subgraph Validation & Routing
        FastAPIRouter["FastAPI Router (predictions.py)"]
        PydanticCheck["Pydantic Schema Validation (claims.py)"]
    end

    subgraph Service Layer & LRU Caches
        ClassicService["Classical Service (classical_service.py)"]
        DLService["Deep Learning Service (dl_service.py)"]
        PrepCache["Cached Preprocessor (preprocessor.joblib)"]
        ModelCache["Cached Model Checkpoints (.joblib / .pt)"]
    end

    subgraph Execution Engines
        SklearnInference["scikit-learn / XGBoost Prediction"]
        TorchInference["PyTorch Neural Inference (torch.inference_mode)"]
        AEInference["Autoencoder Reconstruction (MSE vs 0.1286)"]
    end

    Request --> FastAPIRouter --> PydanticCheck
    PydanticCheck -->|Route: /predict/ml| ClassicService
    PydanticCheck -->|Route: /predict/dl| DLService

    ClassicService --> PrepCache --> SklearnInference
    DLService --> PrepCache --> ModelCache

    ModelCache -->|Supervised Models| TorchInference
    ModelCache -->|Autoencoder| AEInference
```

---

## 2. Server Entry Point & Router Hierarchy (`app/main.py`)

The application is initialized with clean separation of health monitoring and prediction endpoints:

```python
from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.predictions import router as predictions_router

app = FastAPI(title="Health Fraud ML Service", version="0.1.0")
# Registers RequestValidationError `validation_error_handler` (422 without echoing rejected intake values / NaN)
app.include_router(health_router)
app.include_router(predictions_router)
```

Interactive OpenAPI documentation is automatically served at:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

---

## 3. Strict Input & Output Schemas (`app/schemas/claims.py`)

To ensure data integrity and prevent schema poisoning, input validation enforces `extra="forbid"`:

> [!NOTE]
> **Superseded (verified 2026-11-11):** In [`ml-service/app/schemas/claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py), `ClaimInput` uses `ConfigDict(extra="forbid", allow_inf_nan=False)` to reject non-finite floats (`NaN`, `Infinity`) at validation time. The illustrative snippet below omits `allow_inf_nan=False`.

```python
class ClaimInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ClaimAmount: float = Field(ge=0)
    ClaimDate: date
    PatientAge: int = Field(ge=0, le=120)
    PatientGender: Literal["F", "M"]
    ProviderSpecialty: Literal[
        "Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"
    ]
    PatientIncome: float = Field(ge=0)
    PatientMaritalStatus: Literal["Divorced", "Married", "Single", "Widowed"]
    PatientEmploymentStatus: Literal["Employed", "Retired", "Student", "Unemployed"]
    ClaimType: Literal["Emergency", "Inpatient", "Outpatient", "Routine"]
    ClaimSubmissionMethod: Literal["Online", "Paper", "Phone"]
    Cluster: int = Field(ge=0, le=3)

    # Optional descriptive identifiers (excluded from model input)
    ClaimID: str | None = None
    PatientID: str | None = None
    ProviderID: str | None = None
    DiagnosisCode: str | None = None
    ProcedureCode: str | None = None
    ClaimStatus: Literal["Approved", "Denied", "Pending"] | None = None
    ProviderLocation: str | None = None
```

### Standardized Prediction Response (`PredictionResponse`)
Every prediction returns complete diagnostic metadata alongside the classification:

> [!NOTE]
> **Superseded (verified 2026-11-11):** In [`ml-service/app/schemas/claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py), `PredictionResponse` also includes `score_kind: str = "uncalibrated classifier score"`, `reconstruction_error: float | None = None`, and `anomaly_threshold: float | None = None` (for `Autoencoder` inference). The illustrative snippet below is preserved untouched.

```python
class PredictionResponse(BaseModel):
    model_name: str
    model_version: str
    prediction: Literal["Fraud", "Legitimate"]
    fraud_score: float = Field(ge=0, le=1)
    score_is_calibrated: bool
    feature_count: int
    feature_contract: str
    consumed_input_fields: list[str]
    excluded_input_fields: list[str]
```

---

## 4. Classical ML Inference Service (`app/services/classical_service.py`)

Handles inference across all 6 classical/tabular classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`):
1. **Memory Caching:** Uses `@lru_cache(maxsize=1)` for the preprocessor and `@lru_cache(maxsize=6)` for all 6 classical/tabular model artifacts (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`), loading files from disk once upon initial query.
2. **Temporal Feature Extraction:** Converts the ISO `ClaimDate` into three discrete predictors:
   $$\text{ClaimYear} = \text{date.year}, \quad \text{ClaimMonth} = \text{date.month}, \quad \text{ClaimDayOfWeek} = \text{date.weekday()}$$
3. **Probability Extraction:**
   - For probabilistic estimators (`RandomForest`, `GradientBoosting`, `LogisticRegression`):
     $$p = \text{model.predict\_proba}(X)[:, 1]$$
   - For estimators exposing raw decision margins (`SVM`):
     $$p = \sigma(\text{decision\_function}(X)) = \frac{1}{1 + \exp(-\text{margin})}$$
4. **Classification Rule:** Thresholded at $0.50$ (or optimal validation cutoff).

---

## 5. Deep Learning Inference Service (`app/services/dl_service.py`)

Handles all five deep learning architectures (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`):

```python
CHECKPOINT_MAP: dict[str, Path] = {
    "MLP": MODELS_DIR / "mlp" / "mlp_best.pt",
    "ResidualMLP": MODELS_DIR / "residualmlp" / "residualmlp_best.pt",
    "CNN1D": MODELS_DIR / "cnn1d" / "cnn1d_best.pt",
    "TabTransformer": MODELS_DIR / "tabtransformer" / "tabtransformer_best.pt",
    "Autoencoder": MODELS_DIR / "autoencoder" / "autoencoder_best.pt",
}
```

### Execution Logic for Supervised Models
1. Input is preprocessed into the 29-element dense float array.
2. Tensor is created: `tensor = torch.from_numpy(features.astype(np.float32))`.
3. Executed in evaluation mode:
   ```python
   with torch.inference_mode():
       logit = float(model(feat_tensor).item())
       fraud_score = float(torch.sigmoid(torch.tensor(logit)).item())
   ```
4. Output is classified: `"Fraud"` if `fraud_score >= 0.50` else `"Legitimate"`.

### Execution Logic for the Autoencoder Anomaly Detector
1. Input tensor is passed through `model.reconstruction_error(feat_tensor)` (MSE across the 29 features):
   ```python
   with torch.inference_mode():
       recon_error = float(model.reconstruction_error(feat_tensor).item())
   ```
2. The decision compares `recon_error >= threshold` (checkpoint `threshold = 0.1286`, fallback `0.1`), and the display score applies a scaled sigmoid centered at the threshold:
   ```python
   fraud_score = float(1.0 / (1.0 + np.exp(-(recon_error - threshold) * 5.0 / max(threshold, 1e-8))))
   prediction = "Fraud" if recon_error >= threshold else "Legitimate"
   ```
3. Sets `score_is_calibrated = False` to inform clients that this value is a reconstruction-error sigmoid proxy rather than a calibrated probability.

---

## 6. Thread Safety, Caching & Concurrency Optimization

- **Zero-Copy Read-Only Caching:** Preprocessor and model weights are loaded once on demand via `@lru_cache` and remain immutable in memory across concurrent FastAPI/Uvicorn requests.
- **Inference-Mode Execution:** Wrapping forward passes in `torch.inference_mode()` disables autograd tracking and view-version counting inside [`app/services/dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py) and [`app/services/mlp_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/mlp_service.py), minimizing per-request memory overhead.
- **CPU / Device Placement:** Models load on the resolved Torch device (`cpu` or `cuda` when available in `dl_service.py`) in `.eval()` mode prior to scoring.

---

## 7. Automated Smoke Testing (`smoke_test.py`)

An integrated verification script validates that all 11 models (6 classical/tabular classifiers including `DenseMLP` + 5 deep learning architectures) are operational (`allow_inf_nan=False`, non-echoing `422` validation handler, `score_kind` calibration metadata):
```powershell
python ml-service\smoke_test.py
```
Outputs validation status, model response latencies, and confirmation that predictions match contract boundaries.

**Evidence:** `ml-service/app/main.py`, `ml-service/app/schemas/claims.py`, `ml-service/app/services/classical_service.py`, `ml-service/app/services/dl_service.py`, `ml-service/smoke_test.py`.
