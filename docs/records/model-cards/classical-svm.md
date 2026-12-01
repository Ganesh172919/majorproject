---
title: "Model Card: SVM (RBF)"
description: Soft-margin Support Vector Machine with RBF kernel and Platt probability calibration, maximizing the geometric margin between fraud and legitimate claim clusters.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/svm.joblib", "Approch-1/src/models/svm_model.py"]
---

# Model Card: SVM with RBF Kernel (Approach 1 — Classical ML)

## 1. Model Details

- **Architecture:** scikit-learn `SVC` — Soft-margin Support Vector Classifier with Radial Basis Function (RBF) kernel. Implicitly maps tabular features into an infinite-dimensional Hilbert space where fraud clusters become linearly separable. Platt sigmoid calibration converts geometric margins into calibrated probabilities.
- **Primary Checkpoint:** `Approch-1/models/svm.joblib`
- **Framework:** `scikit-learn` (default project version)
- **Hyperparameters (from `Approch-1/src/models/svm_model.py`):**

  | Parameter | Value | Notes |
  |---|---|---|
  | `C` | 1.0 | Regularization penalty (box constraint): trades margin maximization against slack tolerance |
  | `kernel` | `'rbf'` | Radial Basis Function: K(xᵢ, xⱼ) = exp(−γ ‖xᵢ − xⱼ‖²₂) |
  | `gamma` | `'scale'` | γ = 1 / (D × Var(X)); auto-scales to feature variance |
  | `class_weight` | `'balanced'` | Effective penalty multiplier C₁/C₀ = N_neg/N_pos ≈ 15.67 |
  | `probability` | `True` | Platt sigmoid calibration enabled (requires internal cross-validation) |
  | `random_state` | 42 | Platt calibration fold-shuffling seed |

- **Additional capabilities:** `decision_function()` returns signed geometric distance to the separating hyperplane; `get_support_vector_stats()` reports support vector counts and sparsity ratio.

## 2. Quantitative Performance (Holdout Test Set)

> Source: `SUBMISSION_VERIFICATION_REPORT.md`

| Metric | Value |
|---|---|
| Precision | **0.8696** |
| Recall | **1.0000** (zero missed fraud) |
| F1 Score | **0.9302** |
| PR-AUC | **0.9780** |
| ROC-AUC | **0.9950** |
| Inference Latency | 2.4 ms |

**Perfect recall** — not a single fraud claim is missed. Precision is lower than tree ensembles due to soft margin violations by legitimate claims near the boundary.

### Mathematical Basis

Under class-asymmetric penalty (`class_weight='balanced'`):
- Fraud support vectors may have dual variables up to C₁ ≈ 8.33 × C
- Legitimate support vectors are bounded by C₀ ≈ 0.53 × C

Ratio C₁/C₀ = N_neg/N_pos ≈ 15.67 ensures fraud minority points exert sufficient dual pull to steer the hyperplane, overcoming the 94% majority class dominance.

## 3. Input & Output Contract

- **Input:** 29-feature vector — 7 numeric + 22 one-hot encoded categoricals (see `Approch-1/src/config.py`). **Requires standard scaling** (`StandardScaler`) on numeric features; the RBF kernel is sensitive to feature scale (γ = 1/(D·Var(X)) assumes comparable variance).
- **Intake regime (28-feature):** `Cluster` excluded from the intake pathway.
- **Target Leakage Safeguard:** `ClaimStatus` strictly excluded (`LEAKY_COLUMNS`). `ClaimID`, `PatientID`, `ProviderID` stripped.
- **Output:** Calibrated fraud probability P(y=1|x) ∈ [0.0, 1.0] via Platt sigmoid post-processing of the raw decision function. Decision threshold 0.5.

> [!NOTE]
> The raw `decision_function` output is a signed geometric margin distance, not a probability. Always use `predict_proba` for calibrated scores.

## 4. Known Limitations

- **Quadratic training complexity:** Kernel SVM has training complexity O(N²) to O(N³) in sample count. This is acceptable for the 3,150-claim dataset but does not scale to millions of claims without approximation methods (e.g., Nyström kernel approximation).
- **Platt calibration requires internal CV:** Enabling `probability=True` fits an additional sigmoid over cross-validation folds, increasing training time.
- **Non-interpretable predictions:** Unlike Logistic Regression (exact log-odds decomposition) or Random Forest (Gini importances), SVM offers no native per-feature attribution. SHAP kernel approximation would be required for clinical audit trails.
- **Feature scaling sensitivity:** Incorrect scaling (e.g., omitting `StandardScaler`) dramatically degrades RBF kernel performance.
- **No feature importances:** SVM does not expose feature-level importance; the `get_support_vector_stats()` method only reports structural support vector quantities.

**Evidence:** `Approch-1/models/svm.joblib`, `Approch-1/src/models/svm_model.py`, `SUBMISSION_VERIFICATION_REPORT.md`
