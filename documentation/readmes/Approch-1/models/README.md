# Approach 1 Serialized Model Checkpoints (`Approch-1/models/`)

## 1. Directory Overview

This directory houses the serialized scikit-learn, XGBoost, and PyTorch model checkpoints trained under the frozen 29-feature baseline contract.

---

## 2. Checkpoint Inventory

| Checkpoint File | Algorithm / Topology | Serialization Format | Trainable Units / Estimators |
|---|---|---|---|
| `RandomForest.joblib` | Random Forest Classifier | `joblib` | 300 de-correlated bagging decision trees |
| `XGBoost.joblib` | Extreme Gradient Boosting | `joblib` | 100 boosted tree estimators (`max_depth=6`) |
| `GradientBoosting.joblib` | HistGradientBoosting | `joblib` | 100 histogram-binned tree estimators |
| `SVM.joblib` | Support Vector Machine | `joblib` | RBF kernel support vectors and dual coefficients |
| `LogisticRegression.joblib` | Logistic Regression | `joblib` | L2-regularized weight vector (29 coefficients + bias) |
| `DenseMLP.joblib` | Tabular Neural Network (`FraudDenseMLP`) | `joblib` | `sklearn.neural_network.MLPClassifier` (`128 -> 64 -> 32 -> 1`, ReLU) |

---

## 3. Retraining Artifacts
To regenerate all checkpoints from the raw Excel workbook:
```powershell
python Approch-1\scripts\train_all_models.py
```
Checkpoints are loaded read-only by the Python ML microservice (`ml-service/app/services/classical_service.py`).
