# Submission Multi-Regime Fitted Model Artifacts (`submission/models/`)

## 1. Directory Overview

This directory stores the fitted scikit-learn models (`.joblib`), PyTorch checkpoints (`.pt`), and feature contracts across all four experimental regimes.

---

## 2. Experimental Subdirectories

| Subdirectory | Input Dimension | Excluded Features | Description |
|---|---|---|---|
| `baseline/` | 29 | Identifiers | Original contract including `Cluster`. Models: `RandomForest`, `XGBoost`, `GradientBoosting`, `SVM`, `LogisticRegression`, `MLP`, `ResidualMLP`, `CNN1D`. |
| `intake/` | 28 | `Cluster` | Evaluates real-world intake generalization when upstream cohort cluster groupings are omitted. |
| `no_amount/` | 27 | `Cluster` & `ClaimAmount` | Evaluates non-financial behavioral signal (specialty, demographics, submission channel). |
| `temporal/` | 28 | Intake contract | Evaluated chronologically by `ClaimDate` (70% train, 15% validation, 15% test). |

Each subfolder contains the fitted `preprocessor.joblib`, `contract.json`, classical `.joblib` models, and neural `.pt` checkpoints.
