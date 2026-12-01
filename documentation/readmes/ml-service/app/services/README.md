# ML Service Execution Engines & LRU Caches (`ml-service/app/services/`)

## 1. File-by-File Technical Reference

### [`classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py)
- **Role:** Inference service for the 5 Approach 1 classical classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`).
- **Artifacts Loaded:**
  - Read-only `Approch-1/data/processed/preprocessor.joblib` via `@lru_cache(maxsize=1)`.
  - Read-only models from `Approch-1/models/*.joblib` via `@lru_cache(maxsize=5)`.
- **Inference Steps:**
  1. Converts `ClaimInput` into a single-row pandas DataFrame via `_frame_from_claim()`.
  2. Derives temporal variables (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`) from `ClaimDate`.
  3. Transforms DataFrame through the cached preprocessor into a 29-element float vector.
  4. Extracts probability via `predict_proba(X)[:, 1]` or sigmoid over raw margins (`scipy.special.expit(decision_function(X))`).
  5. Returns `PredictionResponse`.

### [`dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py)
- **Role:** Unified inference service for all 5 Approach 2 PyTorch architectures (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`).
- **Checkpoints Loaded:** Reads `.pt` checkpoints from `Approch-2-DL/models/` and caches loaded `nn.Module` instances in evaluation mode (`model.eval()`).
- **Inference Steps:**
  1. Preprocesses claim input into a dense 29-element `float32` tensor.
  2. Executes forward pass under `torch.inference_mode()`.
  3. **Supervised Architectures:** Evaluates $\hat{p} = \sigma(\text{logit})$ and flags `"Fraud"` if $\hat{p} > 0.5$.
  4. **Autoencoder:** Computes MSE reconstruction error $\frac{1}{29} \sum (x_j - \hat{x}_j)^2$. Flags `"Fraud"` if $\text{MSE} > 0.1286$. Sets `score_is_calibrated = False`.

### [`mlp_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/mlp_service.py)
- **Role:** Dedicated legacy inference module for the baseline PyTorch MLP model maintained for backward compatibility.

> [!NOTE]
> **Service Implementation Sync (Verified 2026-11-11):**
> - [`classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py) supports all 6 Approach 1 classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP`) with `@lru_cache(maxsize=6)`.
> - [`dl_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/dl_service.py) applies `scipy.special.expit` for numerically safe sigmoid conversion, reads `Autoencoder` thresholds dynamically from the checkpoint metadata when available, and populates `score_kind` (`"normalized reconstruction anomaly score; not probability"` vs. `"uncalibrated neural sigmoid score"`).
