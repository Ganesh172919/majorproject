# Submission Temporal Split Checkpoints (`submission/models/temporal/`)

## 1. Directory Overview

Contains fitted models and preprocessing contracts for the **Chronological Temporal (28-feature)** validation regime. Claims are sorted chronologically by `ClaimDate` and partitioned sequentially (earliest 70% train, middle 15% validation, latest 15% test) without `Cluster` to test robustness against temporal drift.

---

## 2. File-by-File Artifact Inventory

- `contract.json`: 28-feature intake contract applied to chronologically partitioned cohorts.
- `preprocessor.joblib`: Fitted scikit-learn `ColumnTransformer` calibrated strictly on historical earliest-70% claims.
- **Classical Model Checkpoints (`.joblib`):**
  - `LogisticRegression.joblib` (971 B)
  - `RandomForest.joblib` (4,603,849 B)
  - `XGBoost.joblib` (87,571 B)
  - `SVM.joblib` (116,395 B)
  - `GradientBoosting.joblib` (69,568 B)
- **Neural Network Checkpoints (`.pt`):**
  - `MLP.pt` (18,725 B)
  - `ResidualMLP.pt` (79,431 B)
  - `CNN1D.pt` (62,705 B)
