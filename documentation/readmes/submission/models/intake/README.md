# Submission Intake Regime Checkpoints (`submission/models/intake/`)

## 1. Directory Overview

Contains fitted models and preprocessing contracts for the **Intake (28-feature)** ablation regime (`Stratified 70% / 15% / 15%` split strictly excluding `Cluster` to prevent unsupervised cluster leakage at real-time claim intake).

---

## 2. File-by-File Artifact Inventory

- `contract.json`: 28-feature contract schema excluding `Cluster` (and identifiers/`ClaimStatus`).
- `preprocessor.joblib`: Fitted scikit-learn `ColumnTransformer` yielding 28 scaled/encoded columns.
- **Classical Model Checkpoints (`.joblib`):**
  - `LogisticRegression.joblib` (971 B)
  - `RandomForest.joblib` (4,147,513 B)
  - `XGBoost.joblib` (91,786 B)
  - `SVM.joblib` (111,755 B)
  - `GradientBoosting.joblib` (72,256 B)
- **Neural Network Checkpoints (`.pt`):**
  - `MLP.pt` (18,725 B)
  - `ResidualMLP.pt` (79,431 B)
  - `CNN1D.pt` (62,705 B)

Exported to `submission/website/dist/models/intake_*.json` for default live intake inference in the standalone browser lab.
