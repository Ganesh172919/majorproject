---
title: "Model Card: Logistic Regression"
description: L2-regularized binary logistic regression with inverse class-frequency weighting, serving as the transparent linear parametric baseline with the lowest inference latency in the ensemble.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/logistic_regression.joblib", "Approch-1/src/models/logistic_regression.py"]
---

# Model Card: Logistic Regression (Approach 1 — Classical ML)

## 1. Model Details

- **Architecture:** scikit-learn `LogisticRegression` — L2-regularized binary logistic regression. The posterior fraud probability model is: P(Y=1 | x) = σ(wᵀx + b) = 1 / (1 + exp(−(wᵀx + b))). Serves as the transparent, fully interpretable linear parametric baseline.
- **Primary Checkpoint:** `Approch-1/models/logistic_regression.joblib`
- **Framework:** `scikit-learn` (default project version; L2 penalty is the solver default for lbfgs)
- **Hyperparameters (from `Approch-1/src/models/logistic_regression.py`):**

  | Parameter | Value | Notes |
  |---|---|---|
  | `C` | 1.0 | Inverse L2 regularization strength (smaller = stronger regularization) |
  | `max_iter` | 2000 | Maximum L-BFGS iterations to convergence |
  | `class_weight` | `'balanced'` | Per-class loss multiplier w₁/w₀ ≈ 15.67 |
  | `solver` | `'lbfgs'` | Limited-memory Broyden-Fletcher-Goldfarb-Shanno quasi-Newton optimizer |
  | `random_state` | 42 | Random seed |
  | *(penalty)* | `'l2'` | Default for lbfgs; not passed explicitly for scikit-learn ≥1.9 compatibility |

- **Additional capabilities:**
  - `get_coefficients()` — signed feature weights wⱼ (directional influence on fraud log-odds)
  - `get_odds_ratios()` — ORⱼ = exp(wⱼ); >1.0 = risk-increasing, <1.0 = protective
  - `explain_sample_linear()` — exact additive per-feature log-odds decomposition (white-box XAI)

## 2. Quantitative Performance (Holdout Test Set)

> Source: `SUBMISSION_VERIFICATION_REPORT.md`

| Metric | Value |
|---|---|
| Precision | **0.8333** |
| Recall | **1.0000** (zero missed fraud) |
| F1 Score | **0.9091** |
| PR-AUC | **0.9632** |
| ROC-AUC | **0.9912** |
| Inference Latency | **0.8 ms** |

**Fastest model** in the entire Approach 1 ensemble at 0.8 ms. Achieves perfect recall at the cost of the lowest precision, consistent with the linear model's smooth decision boundary extrapolating into sparse regions.

### Mathematical Basis

Balanced class weighting applies asymmetric penalties to the L2-regularized cross-entropy:

```
L_w(y, F) = - Σᵢ wᵧᵢ · [yᵢ log σ(zᵢ) + (1−yᵢ) log(1 − σ(zᵢ))] + ½‖w‖²₂ / C
```

An undetected fraud claim (y=1) penalizes the optimizer 15.67× more than a false positive on a legitimate claim. L-BFGS approximates the inverse Hessian using the m most recent position/gradient displacement pairs, avoiding O(D²) memory.

## 3. Input & Output Contract

- **Input:** 29-feature vector — 7 numeric (`ClaimAmount`, `PatientAge`, `PatientIncome`, `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`, `Cluster`) + 22 one-hot encoded categoricals. Numeric features **must be standardized** (`StandardScaler`) before passing to this model.
- **Intake regime (28-feature):** `Cluster` excluded from the intake pathway.
- **Target Leakage Safeguard:** `ClaimStatus` strictly excluded (`LEAKY_COLUMNS` in `config.py`). `ClaimID`, `PatientID`, `ProviderID` stripped from feature vectors.
- **Output:** Calibrated fraud probability P(y=1|x) ∈ [0.0, 1.0] via `predict_proba`; decision threshold 0.5. The model is fully white-box: every prediction can be decomposed into an exact weighted sum of feature contributions via `explain_sample_linear`.

## 4. Known Limitations

- **Linear decision boundary:** Cannot capture multi-way feature interactions (e.g., Cluster=1 AND ClaimAmount > $8,000) without manual polynomial feature engineering. This is the primary driver of lower precision vs. tree ensembles.
- **Requires feature scaling:** lbfgs is sensitive to feature scale; unscaled inputs will degrade convergence and classification performance.
- **Lowest non-linear expressivity:** Among all Approach 1 models, Logistic Regression has the lowest capacity; it is intended as an interpretability benchmark, not a production classifier.
- **Odds Ratio interpretation requires caution:** ORⱼ = exp(wⱼ) is a marginal ceteris-paribus estimate; it does not account for feature correlations or interaction effects in the population.
- **No epistemic uncertainty:** Unlike the Random Forest, there is no ensemble disagreement signal to identify claims near the decision boundary.

**Evidence:** `Approch-1/models/logistic_regression.joblib`, `Approch-1/src/models/logistic_regression.py`, `SUBMISSION_VERIFICATION_REPORT.md`
