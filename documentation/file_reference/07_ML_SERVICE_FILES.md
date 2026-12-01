# 07 · ML Inference Microservice: FastAPI (`ml-service/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `13` non-`.md` files** (FastAPI app, schema models, inference service engines, configurations, smoke test runner) and linking to all **relocated directory `README.md` files** under [`documentation/readmes/ml-service/`](../readmes/ml-service/README.md).
>
> **Role & Architecture:** Port `:8000` dedicated high-throughput inference microservice. Implements an LRU-cached model server executing real-time predictions across all 6 Classical estimators (from Approach 1) and all 5 PyTorch Deep Learning models (from Approach 2). Features strict Pydantic validation forbidding extraneous keys (`extra="forbid"`) to guarantee zero feature leakage.

---

## 1. Subsystem File Inventory & Directory Structure

| File Path | Size (B) | Lines | Primary Responsibility & Role |
|---|---:|---:|---|
| `ml-service/requirements.txt` | 111 | 6 | Microservice dependency manifest (`fastapi`, `uvicorn`, `torch`, `scikit-learn`, `joblib`, `pydantic`) |
| `ml-service/smoke_test.py` | 1,402 | 45 | Automated integration smoke test verifying health, classical inference, and neural inference endpoints |
| `ml-service/app/main.py` | 1,071 | 35 | FastAPI application factory, CORS middleware, lifespan events, and router registration |
| `ml-service/app/__init__.py` | 0 | 0 | Package marker |
| `ml-service/app/api/__init__.py` | 0 | 0 | Package marker |
| `ml-service/app/api/health.py` | 145 | 8 | Health check endpoint returning status and service name |
| `ml-service/app/api/predictions.py` | 2,922 | 80 | Primary prediction router (`POST /predict/classical`, `POST /predict/dl`, `POST /predict/batch`) |
| `ml-service/app/schemas/__init__.py` | 113 | 4 | Exports schema models |
| `ml-service/app/schemas/claims.py` | 2,835 | 61 | Strict Pydantic contracts: `ClaimInput` (`extra="forbid"`) and `PredictionResponse` |
| `ml-service/app/services/__init__.py` | 0 | 0 | Package marker |
| `ml-service/app/services/classical_service.py` | 4,755 | 119 | LRU-cached Scikit-learn inference service loading Approach 1 `.joblib` estimators and preprocessor |
| `ml-service/app/services/dl_service.py` | 7,299 | 191 | Multi-model PyTorch inference service loading 5 Deep Learning checkpoints (`mlp`, `residualmlp`, `cnn1d`, `tabtransformer`, `autoencoder`) |
| `ml-service/app/services/mlp_service.py` | 5,733 | 145 | Specialized MLP runner featuring calibrated Platt probability scaling |
| Relocated Directory READMEs (`5` files) | — | — | Preserved under `documentation/readmes/ml-service/` |
| **Total Subsystem** | **13** | — | **18 total files accounted for** |

---

## 2. Dependency Manifest & Service Configuration

### `ml-service/requirements.txt` (`111` bytes · `6` lines)
- Pins runtime dependencies:
  - `fastapi>=0.100.0`
  - `uvicorn>=0.22.0`
  - `pydantic>=2.0.0`
  - `torch>=2.0.0`
  - `scikit-learn>=1.3.0`
  - `joblib>=1.3.0`

### `ml-service/app/main.py` (`1,071` bytes · `35` lines)
- Initializes FastAPI app: `app = FastAPI(title="Health Insurance Fraud Detection ML Service", version="1.0.0")`.
- Configures CORS for localhost origins (`:5173`, `:3000`, `:8001`).
- Mounts routers:
  - `app.include_router(health.router, tags=["Health"])`
  - `app.include_router(predictions.router, tags=["Predictions"])`
- Implements lifespan handler verifying presence of preprocessor and model directories at startup.

---

## 3. Strict Data Contracts & Schema Validation (`app/schemas/claims.py`)

### Input Contract: `ClaimInput`
- Configured with `model_config = ConfigDict(extra="forbid", allow_inf_nan=False)`:
  - `extra="forbid"`: Disallows extraneous or unrecognized fields to prevent accidental feature leakage.
  - `allow_inf_nan=False`: Disallows `NaN` or `Infinity` values, preventing downstream numerical instability in PyTorch and Scikit-learn models.
- **11 Required Intake Attributes (Direct Model Input):**
  1. `ClaimAmount: float` (`ge=0`)
  2. `ClaimDate: date`
  3. `PatientAge: int` (`0 <= age <= 120`)
  4. `PatientGender: Literal["F", "M"]`
  5. `ProviderSpecialty: Literal["Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"]`
  6. `PatientIncome: float` (`ge=0`)
  7. `PatientMaritalStatus: Literal["Divorced", "Married", "Single", "Widowed"]`
  8. `PatientEmploymentStatus: Literal["Employed", "Retired", "Student", "Unemployed"]`
  9. `ClaimType: Literal["Emergency", "Inpatient", "Outpatient", "Routine"]`
  10. `ClaimSubmissionMethod: Literal["Online", "Paper", "Phone"]`
  11. `Cluster: int` (`0 <= cluster <= 3`)
- **7 Optional Metadata Attributes (Descriptive Only; Excluded from Model Matrix):**
  - `ClaimID`, `PatientID`, `ProviderID` (High-cardinality ID columns)
  - `DiagnosisCode`, `ProcedureCode`, `ProviderLocation` (High-cardinality text)
  - `ClaimStatus` (Post-adjudication leakage column; strictly excluded from feature vector)

### Output Contract: `PredictionResponse`
```python
class PredictionResponse(BaseModel):
    model_name: str
    model_version: str
    prediction: Literal["Fraud", "Legitimate"]
    fraud_score: float                   # Range [0.0, 1.0]
    score_is_calibrated: bool            # True for supervised; False for Autoencoder
    feature_count: int                   # 29 features
    feature_contract: str                # Contract description
    consumed_input_fields: list[str]     # 11 intake fields
    excluded_input_fields: list[str]     # Stripped metadata fields
    score_kind: str                      # "calibrated probability" | "reconstruction error"
    reconstruction_error: float | None   # Non-null only for Autoencoder
```

---

## 4. Model Serving Engines (`app/services/`)

### `app/services/classical_service.py` (`4,755` bytes · `119` lines)
- **Role:** Serves the 6 Approach 1 classical estimators (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`).
- **Caching Layer:**
  - `@lru_cache(maxsize=1) _load_preprocessor()`: Loads `Approch-1/data/processed/preprocessor.joblib` once on initial call and persists in memory.
  - `@lru_cache(maxsize=6) _load_model(model_name)`: Loads model `.joblib` checkpoints lazily, caching each estimator.
- **Inference Pipeline:**
  - Extracts `ClaimDate` components (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`).
  - Assembles DataFrame row matching fitted preprocessor schema.
  - Executes `preprocessor.transform(df)`.
  - Computes probability using `model.predict_proba(X)` or `scipy.special.expit(model.decision_function(X))`.
  - Evaluates against decision threshold `0.5` to output binary prediction.

### `app/services/dl_service.py` (`7,299` bytes · `191` lines)
- **Role:** Serves the 5 Approach 2 PyTorch Deep Learning architectures (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`).
- **Checkpoint Mapping:**
  - `MLP` -> `Approch-2-DL/models/mlp/mlp_best.pt`
  - `ResidualMLP` -> `Approch-2-DL/models/residualmlp/residualmlp_best.pt`
  - `CNN1D` -> `Approch-2-DL/models/cnn1d/cnn1d_best.pt`
  - `TabTransformer` -> `Approch-2-DL/models/tabtransformer/tabtransformer_best.pt`
  - `Autoencoder` -> `Approch-2-DL/models/autoencoder/autoencoder_best.pt`
- **Inference Execution:**
  - Preprocesses input into 29-dimensional vector using Approach 1 fitted `ColumnTransformer`.
  - Converts vector to `torch.tensor(x, dtype=torch.float32)`.
  - For supervised models (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`):
    - Computes `prob = torch.sigmoid(model(tensor)).item()`.
    - Returns `score_is_calibrated=True`.
  - For unsupervised `Autoencoder`:
    - Computes reconstruction error `err = ((x - x_hat) ** 2).mean().item()`.
    - Evaluates against calibrated threshold (`threshold = 0.5`).
    - Returns `score_is_calibrated=False`, `reconstruction_error=err`.

### `app/services/mlp_service.py` (`5,733` bytes · `145` lines)
- Specialized low-latency serving path for the baseline MLP model with Platt calibration and per-sample latency tracing.

---

## 5. API Endpoints & Verification

### Endpoints (`app/api/predictions.py`)
- `POST /predict/classical`:
  - Query parameter: `?model=RandomForest` (or `LogisticRegression`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`).
  - Request Body: JSON payload matching `ClaimInput`.
  - Response: `PredictionResponse`.
- `POST /predict/dl`:
  - Query parameter: `?model=TabTransformer` (or `MLP`, `ResidualMLP`, `CNN1D`, `Autoencoder`).
  - Request Body: JSON payload matching `ClaimInput`.
  - Response: `PredictionResponse`.
- `POST /predict/batch`:
  - Accepts list of claims `List[ClaimInput]` for high-throughput batch evaluation.

### `ml-service/smoke_test.py` (`1,402` bytes · `45` lines)
- Automated verification script:
  - Submits mock legitimate and fraudulent claims to `/predict/classical` and `/predict/dl`.
  - Verifies HTTP 200 responses, schema compliance, and probability bounds (`0.0 <= fraud_score <= 1.0`).

---

**Navigation:** [← 06 Frontend Dashboard](06_FRONTEND_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [08 Submission Package →](08_SUBMISSION_FILES.md)
