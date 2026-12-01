# ML Microservice Detailed File-by-File Technical Specification (`ml-service/`)

> **Directory Scope:** `ml-service/` (all `14` Python/config/test files + `5` folder `README.md` guides = `19` active files)  
> **Runtime Stack:** FastAPI + Uvicorn (`:8000`) + Pydantic v2 + PyTorch CPU + scikit-learn + XGBoost + joblib.  
> **Design Principle:** Read-only model consumer (`DECISIONS.md` #9–10) reusing Approach 1's frozen `preprocessor.joblib` (`29` features) and Approach 2's saved PyTorch `.pt` checkpoints without modifying training artifacts.

---

## 1. Root Configuration, Documentation & Smoke Test (`ml-service/`)

### [`ml-service/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/ml-service/README.md) (`6,751` B)
- **Production & Research Role:** Service architecture guide specifying launch commands (`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir ml-service`), `GET /health` (`{"status": "ok"}`), `/predict/{ml,dl}`, `ClaimInput` rules, and the Autoencoder anomaly mapping formula.

### [`ml-service/requirements.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/requirements.txt) (`111` B)
- **Production Role:** Minimal runtime manifest pinning FastAPI serving and ML/DL inference libraries (`fastapi`, `uvicorn`, `pydantic`, `torch`, `scikit-learn`, `xgboost`, `joblib`, `pandas`, `numpy`, `scipy`).

### [`ml-service/smoke_test.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/smoke_test.py) (`1,402` B, `46` lines)
- **Exports:** `predict(payload)`.
- **Production & Verification Role:** Automated determinism & schema verification script calling `POST http://127.0.0.1:8000/predict` twice with an identical orthopedics emergency fixture (`ClaimAmount=794.07`, `PatientAge=75`, `Cluster=0`). Asserts bitwise/field determinism (`first == second`), `model_name == "MLP"`, `feature_count == 29`, `score_is_calibrated is False`, `"Fraud" | "Legitimate"` output, and $0 \le \text{fraud\_score} \le 1$.

---

## 2. Core FastAPI Application (`ml-service/app/`)

### [`app/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/__init__.py) (`0` B)
- **Production Role:** Marks `ml-service/app/` as a standard Python package for Uvicorn ASGI resolution (`app.main:app`).

### [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/main.py) (`287` B, `8` lines)
- **Production Role:** Instantiates `app = FastAPI(title="Health Fraud ML Service", version="0.1.0")` and mounts `health_router` (`app.api.health`) and `predictions_router` (`app.api.predictions`).

---

## 3. REST API Routers (`ml-service/app/api/`)

### [`app/api/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/__init__.py) (`0` B)
- **Production Role:** Python package initializer for `app.api.*` modules.

### [`app/api/health.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/health.py) (`145` B, `8` lines)
- **Exports:** `health()`.
- **Endpoint Contract:** `GET /health` returns HTTP `200 OK` with `{"status": "ok"}`.

### [`app/api/predictions.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/predictions.py) (`2,910` B, `62` lines)
- **Exports:** `predict_ml_endpoint()`, `predict_dl_endpoint()`, `predict_default()`.
- **Production Routes & Error Mapping:**
  1. `POST /predict/ml?model=...`: Accepts `ClassicalModelName` (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`; default `"RandomForest"`), delegating to `predict_classical(claim, model)` (`ClaimInput` enforces `allow_inf_nan=False`, with non-echoing `422` `validation_error_handler` and `score_kind` calibration metadata).
  2. `POST /predict/dl?model=...`: Accepts `DLModelName` (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`; default `"MLP"`), delegating to `predict_dl(claim, model)`.
  3. `POST /predict`: Backward-compatible alias calling `predict_dl(claim, "MLP")`.
  - **Exception Handling:** Maps missing `.joblib`/`.pt` checkpoints or missing packages (`FileNotFoundError`, `ModuleNotFoundError`) to HTTP `503 Service Unavailable`, and invalid inputs (`ValueError`, `TypeError`) to HTTP `422 Unprocessable Entity`.

---

## 4. Pydantic Wire Contracts (`ml-service/app/schemas/`)

### [`app/schemas/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/__init__.py) (`113` B, `3` lines)
- **Exports:** Re-exports `ClaimInput` and `PredictionResponse` via `__all__`.

### [`app/schemas/claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py) (`2,494` B, `56` lines)
- **Exports:** `ClaimInput`, `PredictionResponse`.
- **Production & Research Contract:**
  - `ClaimInput` sets `model_config = ConfigDict(extra="forbid")` to reject unknown keys at boundary validation, requires the `11` modeled raw attributes (`ClaimAmount`, `ClaimDate`, `PatientAge`, `PatientGender`, `ProviderSpecialty`, `PatientIncome`, `PatientMaritalStatus`, `PatientEmploymentStatus`, `ClaimType`, `ClaimSubmissionMethod`, `Cluster`), and explicitly isolates `7` leaky/identifier optional fields (`ClaimID`, `PatientID`, `ProviderID`, `DiagnosisCode`, `ProcedureCode`, `ClaimStatus`, `ProviderLocation`) so they are excluded before feature transformation.
  - `PredictionResponse` guarantees explicit audit provenance: `model_name`, `model_version`, `prediction` (`"Fraud" | "Legitimate"`), `fraud_score`, `score_is_calibrated`, `feature_count: 29`, `feature_contract`, `consumed_input_fields`, and `excluded_input_fields`.

---

## 5. Inference Engines & LRU Caching (`ml-service/app/services/`)

### [`app/services/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/__init__.py) (`0` B)
- **Production Role:** Python package initializer for inference services.

### [`app/services/classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py) (`4,700` B, `117` lines)
- **Exports:** `_load_preprocessor()`, `_load_model()`, `_frame_from_claim()`, `predict_classical()`.
- **Production & Research Behavior:**
  - Caches `Approch-1/data/processed/preprocessor.joblib` (`@lru_cache(maxsize=1)`) and all `6` fitted `.joblib` classifiers including `DenseMLP` (`@lru_cache(maxsize=6)`).
  - `_frame_from_claim(claim)` parses `ClaimDate` into `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek` matching training preprocessing exactly.
  - `predict_classical()` computes posterior probability via `predict_proba` (or `scipy.special.expit(decision_function)` fallback if needed), thresholds at `0.50`, and returns `PredictionResponse` with `score_is_calibrated = False`.

### [`app/services/dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py) (`6,967` B, `187` lines)
- **Exports:** `_load_preprocessor()`, `_load_feature_names()`, `_load_model()`, `_frame_from_claim()`, `predict_dl()`.
- **Production & Research Behavior:**
  - Loads all `5` Approach 2 checkpoints on CPU (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`), sets `.eval()`, and runs forward passes inside `torch.inference_mode()`.
  - For supervised classifiers (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`): applies $\sigma(\text{logit})$ and classifies `"Fraud"` at $\ge 0.50$.
  - For unsupervised `Autoencoder`: evaluates MSE reconstruction error via `model.reconstruction_error(feat_tensor)`, classifies `"Fraud"` when `recon_error >= threshold` (checkpoint-saved threshold `0.1286`, fallback `0.1`), and maps the returned UI score via:
    $$\text{fraud\_score} = \frac{1}{1 + \exp\left(-5 \cdot \frac{\text{recon\_error} - \tau}{\max(\tau, 10^{-8})}\right)}$$
    explicitly marking `score_is_calibrated = False`. Also imported in-process by `Approch-1/webapp/app.py` for cross-paradigm synthesis.

### [`app/services/mlp_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/mlp_service.py) (`5,733` B, `146` lines)
- **Exports:** `MLPInferenceService` (`__init__`, `_require_file`, `_load_preprocessor`, `_load_feature_names`, `_load_model`, `_frame_from_claim`, `predict`).
- **Production Role:** Original object-oriented single-model baseline inference service retained for backward compatibility and regression checks; explicitly asserts 29-feature column ordering against `feature_names.txt`.

### Folder Guides (`app/README.md`, `app/api/README.md`, `app/schemas/README.md`, `app/services/README.md`)
- Document per-subpackage FastAPI conventions, schema strictness, and thread-safe LRU cache behavior.

**Evidence:** `ml-service/app/main.py`, `ml-service/app/schemas/claims.py`, `ml-service/app/services/classical_service.py`, `ml-service/app/services/dl_service.py`, `ml-service/smoke_test.py`.
