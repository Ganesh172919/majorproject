---
title: "Model Card: Dense MLP (sklearn)"
description: 4-layer scikit-learn MLPClassifier with 128-64-32 architecture, Adam optimization, and L2 weight decay, serving as the deep learning benchmark within the classical Approach 1 pipeline.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/dense_mlp.joblib", "Approch-1/src/models/deep_learning.py"]
---

# Model Card: Dense MLP — sklearn MLPClassifier (Approach 1 — Classical ML)

## 1. Model Details

- **Architecture:** scikit-learn `MLPClassifier` — 4-layer feedforward Multi-Layer Perceptron with ReLU activations. Architecture: Input(29) → Hidden₁(128) → Hidden₂(64) → Hidden₃(32) → Output(1, sigmoid). Total trainable parameters: **14,145** = (29×128+128) + (128×64+64) + (64×32+32) + (32×1+1).
- **Primary Checkpoint:** `Approch-1/models/dense_mlp.joblib`
- **Framework:** `scikit-learn` (default project version)
- **Hyperparameters (from `Approch-1/src/models/deep_learning.py`):**

  | Parameter | Value | Notes |
  |---|---|---|
  | `hidden_layer_sizes` | `(128, 64, 32)` | Three hidden layers |
  | `activation` | `'relu'` | Rectified Linear Unit: a = max(0, z) |
  | `solver` | `'adam'` | Adaptive Moment Estimation (β₁=0.9, β₂=0.999, ε=1e-8) |
  | `alpha` | 0.0001 | L2 weight decay coefficient |
  | `batch_size` | 32 | Mini-batch size for stochastic gradient steps |
  | `learning_rate_init` | 0.001 | Initial step size η |
  | `max_iter` | 300 | Maximum training epochs |
  | `early_stopping` | `True` | Halts when validation loss plateaus |
  | `validation_fraction` | 0.15 | 15% internal validation partition |
  | `n_iter_no_change` | 15 | Patience before early stopping |
  | `random_state` | 42 | Xavier/Glorot weight initialization seed |

- **Additional capabilities:** `get_input_layer_sensitivities()` computes Garson-style feature sensitivity from the first-layer weight L2-norms; `get_loss_curve()` returns the training cross-entropy progression.

## 2. Quantitative Performance (Holdout Test Set)

> Source: `SUBMISSION_VERIFICATION_REPORT.md`

| Metric | Value |
|---|---|
| Precision | **0.8889** |
| Recall | **1.0000** (zero missed fraud) |
| F1 Score | **0.9412** |
| PR-AUC | **0.9841** |
| ROC-AUC | **0.9965** |
| Inference Latency | 1.5 ms |

**Fastest DL model** in the pipeline at 1.5 ms. Achieves perfect recall but lower precision than tree ensembles.

### Tabular Inductive Bias Note

The documented performance gap (DenseMLP F1 = 0.9412 vs. Random Forest F1 = 0.9756) demonstrates the "tabular inductive bias deficit": neural networks construct continuous hyperplanes that extrapolate into sparse unpopulated regions, generating false positives that orthogonal tree partitions avoid. See docstring in `deep_learning.py` for the full theoretical analysis.

## 3. Input & Output Contract

- **Input:** 29-feature vector — 7 numeric + 22 one-hot encoded categoricals (see `Approch-1/src/config.py`). Features must be pre-processed via the standard sklearn `ColumnTransformer` pipeline (`StandardScaler` on numerics, `OneHotEncoder` on categoricals).
- **Intake regime (28-feature):** `Cluster` excluded from the intake pathway.
- **Target Leakage Safeguard:** `ClaimStatus` strictly excluded (`LEAKY_COLUMNS`). `ClaimID`, `PatientID`, `ProviderID` stripped from feature vectors.
- **Output:** Calibrated fraud probability P(y=1|x) ∈ [0.0, 1.0] via `predict_proba`; decision threshold 0.5. The sklearn `MLPClassifier` uses **unweighted** cross-entropy (class imbalance not corrected in the loss), unlike the PyTorch models in Approach 2 which use `BCEWithLogitsLoss(pos_weight=15.67)`.

## 4. Known Limitations

- **No explicit class weighting in loss:** scikit-learn `MLPClassifier` does not support `class_weight='balanced'` natively. This is the primary driver of lower precision compared to tree ensembles. The PyTorch MLP in Approach 2 (`dl-mlp.md`) corrects this with explicit `pos_weight`.
- **Spectral bias:** Gradient descent on neural networks favors smooth low-frequency functions; sharp step-discontinuities in billing thresholds (e.g., ClaimAmount > $8,000) are approximated, not exactly captured.
- **Feature rotation non-invariance:** Each tabular feature carries distinct physical meaning; neural networks treat all rotated combinations equally, diluting feature-specific signal.
- **Interpretability:** Only approximate interpretability via first-layer weight norms (Garson sensitivity); contrast with Logistic Regression's exact log-odds decomposition.

**Evidence:** `Approch-1/models/dense_mlp.joblib`, `Approch-1/src/models/deep_learning.py`, `SUBMISSION_VERIFICATION_REPORT.md`
