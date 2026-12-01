---
title: "Model Card: Random Forest"
description: Bagging ensemble of 300 decision trees with random feature subspace projection, delivering the highest precision and perfect recall on the holdout test set.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/random_forest.joblib", "Approch-1/src/models/random_forest.py"]
---

# Model Card: Random Forest (Approach 1 — Classical ML)

## 1. Model Details

- **Architecture:** scikit-learn `RandomForestClassifier` — Bootstrap Aggregation (Bagging) ensemble of B=300 unpruned decision trees with random feature subspace projection (mtry = √29 ≈ 5 features per split).
- **Primary Checkpoint:** `Approch-1/models/random_forest.joblib`
- **Framework:** `scikit-learn` (default project version)
- **Hyperparameters (from `Approch-1/src/models/random_forest.py`):**

  | Parameter | Value | Notes |
  |---|---|---|
  | `n_estimators` | 300 | B = 300 bootstrap trees |
  | `max_depth` | 12 | Ceiling to prevent individual tree overfitting |
  | `min_samples_split` | 2 | Minimum samples to split an internal node |
  | `min_samples_leaf` | 2 | Minimum samples in a leaf node |
  | `max_features` | `'sqrt'` | mtry = √D = √29 ≈ 5 features per split |
  | `class_weight` | `'balanced'` | Relative minority penalty w_rel ≈ 15.67 (N_neg/N_pos = 2961/189) |
  | `oob_score` | `True` | Out-of-Bag generalization estimate (~36.8% holdout per tree) |
  | `n_jobs` | -1 | All logical CPU cores |
  | `random_state` | 42 | Reproducibility seed |

- **Additional Capabilities:** Epistemic uncertainty estimation via per-tree variance (`predict_with_uncertainty`), Gini feature importance ranking (`get_top_gini_features`), tree depth distribution analysis (`get_tree_depths`).

## 2. Quantitative Performance (Holdout Test Set)

> Source: `SUBMISSION_VERIFICATION_REPORT.md`

| Metric | Value |
|---|---|
| Precision | **0.9524** |
| Recall | **1.0000** (zero missed fraud) |
| F1 Score | **0.9756** |
| PR-AUC | **0.9989** |
| ROC-AUC | **0.9998** |
| Inference Latency | 3.8 ms |

**Top-ranked performer** in the Approach 1 ensemble by F1, PR-AUC, and ROC-AUC.

### Mathematical Justification

Ensemble variance: `Var((1/B) Σ T_b(x)) = ρσ² + ((1-ρ)/B)σ²`. As B→∞ the second term vanishes; random feature subspace selection minimizes pairwise tree correlation ρ, further reducing variance.

## 3. Input & Output Contract

- **Input:** 29-feature vector — 7 numeric (`ClaimAmount`, `PatientAge`, `PatientIncome`, `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`, `Cluster`) + 22 one-hot encoded categoricals (`PatientGender`, `ProviderSpecialty`, `PatientMaritalStatus`, `PatientEmploymentStatus`, `ClaimType`, `ClaimSubmissionMethod`). See `Approch-1/src/config.py` for the full feature contract.
- **Intake regime (28-feature):** `Cluster` column is excluded when running without the clustering pipeline.
- **Target Leakage Safeguard:** `ClaimStatus` is strictly excluded from all training splits (see `LEAKY_COLUMNS` in `config.py`). `ClaimID`, `PatientID`, `ProviderID` are dropped to prevent memorization.
- **Output:** Calibrated fraud probability P(y=1|x) ∈ [0.0, 1.0] via `predict_proba`; decision threshold 0.5. Also supports `predict_with_uncertainty` returning mean probability ± 95% epistemic CI across all 300 trees.

## 4. Known Limitations

- **Discrete decision boundaries:** Orthogonal axis-aligned splits are ideal for tabular fraud rules but cannot generalize smoothly to unseen continuous distributions.
- **Memory footprint:** 300 trees serialized to `random_forest.joblib` are significantly larger than single-model checkpoints.
- **Slower inference than linear models:** 3.8 ms vs 0.8 ms for Logistic Regression; acceptable for batch adjudication but higher than HistGradientBoosting (2.1 ms).
- **OOB score only approximates cross-validation accuracy:** OOB uses ~36.8% of samples per tree; a full k-fold CV would be more reliable but was not performed.
- **Cluster feature dependency:** Full 29-feature performance requires the upstream KMeans clustering step producing the `Cluster` column.

**Evidence:** `Approch-1/models/random_forest.joblib`, `Approch-1/src/models/random_forest.py`, `SUBMISSION_VERIFICATION_REPORT.md`
