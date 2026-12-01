---
title: "Model Card: HistGradientBoosting"
description: Histogram-discretized gradient boosting classifier with early stopping and L2 regularization, delivering the second-highest F1 score in the classical ensemble.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/hist_gradient_boosting.joblib", "Approch-1/src/models/gradient_boosting.py"]
---

# Model Card: Histogram Gradient Boosting (Approach 1 — Classical ML)

## 1. Model Details

- **Architecture:** scikit-learn `HistGradientBoostingClassifier` — Additive stage-wise functional gradient descent with histogram-discretized feature binning (Ke et al., 2017). Continuous features discretized into K ≤ 256 integer bins, reducing split evaluation from O(N·D) to O(K·D).
- **Primary Checkpoint:** `Approch-1/models/hist_gradient_boosting.joblib`
- **Framework:** `scikit-learn` (default project version)
- **Hyperparameters (from `Approch-1/src/models/gradient_boosting.py`):**

  | Parameter | Value | Notes |
  |---|---|---|
  | `max_iter` | 150 | Maximum boosting iterations (actual may be lower due to early stopping) |
  | `learning_rate` | 0.08 | Shrinkage factor η scaling each tree's contribution |
  | `max_depth` | 6 | Maximum depth per tree |
  | `min_samples_leaf` | 15 | Minimum samples per leaf (prevents spurious small leaves) |
  | `l2_regularization` | 0.1 | L2 regularization on leaf values |
  | `max_bins` | 255 | Discrete integer bins for continuous features (+1 bin reserved for missing values) |
  | `class_weight` | `'balanced'` | Relative minority penalty w_rel ≈ 15.67 |
  | `early_stopping` | `True` | Monitors validation loss; stops if no improvement |
  | `scoring` | `'loss'` | Metric for early stopping |
  | `validation_fraction` | 0.15 | 15% internal validation partition |
  | `n_iter_no_change` | 10 | Patience rounds before early stopping triggers |
  | `random_state` | 42 | Reproducibility seed |

## 2. Quantitative Performance (Holdout Test Set)

> Source: `SUBMISSION_VERIFICATION_REPORT.md`

| Metric | Value |
|---|---|
| Precision | **0.9500** |
| Recall | **0.9500** |
| F1 Score | **0.9500** |
| PR-AUC | **0.9852** |
| ROC-AUC | **0.9976** |
| Inference Latency | 2.1 ms |

**Fastest tree ensemble** at 2.1 ms, trading marginal F1 for throughput advantage over Random Forest.

### Mathematical Basis

At boosting stage m, the pseudo-residual for fraud sample i (y_i = 1) is:
`r_im = w_{y_i} * [y_i - σ(F_{m-1}(x_i))]`

Under balanced class weighting, undetected fraud generates a pseudo-residual 15.67× larger than a misclassified legitimate claim, directing histogram split discovery toward rare billing clusters.

## 3. Input & Output Contract

- **Input:** 29-feature vector — 7 numeric + 22 one-hot encoded categoricals. See `Approch-1/src/config.py` for feature contract.
- **Intake regime (28-feature):** `Cluster` excluded when running without the KMeans pipeline.
- **Target Leakage Safeguard:** `ClaimStatus` strictly excluded (`LEAKY_COLUMNS` in `config.py`). Identifier columns (`ClaimID`, `PatientID`, `ProviderID`) dropped from feature vectors.
- **Output:** Calibrated fraud probability P(y=1|x) ∈ [0.0, 1.0] via `predict_proba`; decision threshold 0.5. Early stopping restores the optimal model checkpoint automatically.

## 4. Known Limitations

- **Precision-recall trade-off:** Unlike Random Forest (Precision=0.9524, Recall=1.0000), this model balances precision and recall equally (both 0.9500), resulting in some missed fraud cases. For zero-miss-fraud use cases, prefer the Random Forest checkpoint.
- **Early stopping variability:** The actual number of boosting iterations depends on training data random seed and the 15% validation split, which may vary between retraining runs.
- **Missing value handling:** Max bins = 255 reserves one bin for missing values natively, but the training dataset has no missing values; this feature is unused.
- **Non-probabilistic bin boundaries:** Histogram discretization introduces quantization error at feature decision boundaries that grows with feature dynamic range.

**Evidence:** `Approch-1/models/hist_gradient_boosting.joblib`, `Approch-1/src/models/gradient_boosting.py`, `SUBMISSION_VERIFICATION_REPORT.md`
