# Submission No-Amount Ablation Checkpoints (`submission/models/no_amount/`)

## 1. Directory Overview

Contains fitted models and preprocessing contracts for the **No-Amount (27-feature)** sensitivity regime, which excludes both `Cluster` and `ClaimAmount` in order to isolate pure behavioral, demographic, temporal, and clinical channel signals.

---

## 2. File-by-File Artifact Inventory

- `contract.json`: 27-feature contract schema excluding `Cluster` and `ClaimAmount`.
- `preprocessor.joblib`: Fitted scikit-learn `ColumnTransformer` for 27 non-monetary attributes.
- **Classical Model Checkpoints (`.joblib`):**
  - `LogisticRegression.joblib` (971 B)
  - `RandomForest.joblib` (11,570,233 B)
  - `XGBoost.joblib` (246,245 B)
  - `SVM.joblib` (247,627 B)
  - `GradientBoosting.joblib` (369,104 B)
- **Neural Network Checkpoints (`.pt`):**
  - `MLP.pt` (18,469 B)
  - `ResidualMLP.pt` (79,175 B)
  - `CNN1D.pt` (60,657 B)
