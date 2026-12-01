# ML Service API Endpoints (`ml-service/app/api/`)

## 1. File-by-File Technical Reference

### [`health.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/health.py)
- **Endpoint:** `GET /health`
- **Role:** Lightweight liveness probe used by container orchestrators and the Node.js Gateway.
- **Response:** `{"status": "healthy", "service": "health-fraud-ml-service", "version": "0.1.0"}`

### [`predictions.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/predictions.py)
- **Endpoints:**
  1. `POST /predict/ml?model=<name>`:
     - Supported Models: `LogisticRegression`, `RandomForest` (default), `XGBoost`, `SVM`, `GradientBoosting`.
     - Executes `predict_classical(claim, model)` and returns `PredictionResponse`.
  2. `POST /predict/dl?model=<name>`:
     - Supported Models: `MLP` (default), `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`.
     - Executes `predict_dl(claim, model)` and returns `PredictionResponse`.
  3. `POST /predict?model=<name>`:
     - Backward-compatible default prediction endpoint pointing to `predict_dl`.
- **Exception Handling:**
  - `FileNotFoundError` / `ModuleNotFoundError` $\rightarrow$ `HTTP 503 Service Unavailable`.
  - `ValueError` / `TypeError` $\rightarrow$ `HTTP 422 Unprocessable Entity`.

> [!NOTE]
> **Updated Classical Allowlist & Validation Sync (Verified 2026-11-11):** `POST /predict/ml?model=<name>` supports **6** models (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP` via [`predictions.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/api/predictions.py)). Validation errors trigger the custom `validation_error_handler` in [`main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/main.py) without echoing raw claim values.
