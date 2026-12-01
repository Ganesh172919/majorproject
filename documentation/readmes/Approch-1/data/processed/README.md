# Processed Feature Contract & Splits (`Approch-1/data/processed/`)

## 1. Directory Overview

Stores the frozen **29-feature leakage-excluded** stratified splits and fitted preprocessing transformer shared by Approach 1 classifiers and the production FastAPI ML microservice (`ml-service/`).

---

## 2. File-by-File Inventory

- `preprocessor.joblib` (4,297 B): Fitted scikit-learn `ColumnTransformer` (`StandardScaler` on 7 numeric columns + `OneHotEncoder` on 6 categorical columns) calibrated strictly on `X_train` (`N=3,150`).
- `feature_names.txt` (703 B): Ordered 29-line canonical feature list (`ClaimAmount` .. `ClaimSubmissionMethod_Phone`) used to enforce runtime feature alignment.
- `X_train.npy` (730,928 B) / `X_train.csv` (250,491 B): Training feature matrix of shape `(3150, 29)` (`float64`/`float32`, 189 fraud cases).
- `X_val.npy` (156,728 B) / `X_val.csv` (53,928 B): Validation feature matrix of shape `(675, 29)` (41 fraud cases).
- `X_test.npy` (156,728 B) / `X_test.csv` (53,930 B): Held-out test feature matrix of shape `(675, 29)` (40 fraud cases).
- `y_train.npy` / `.csv`, `y_val.npy` / `.csv`, `y_test.npy` / `.csv`: Binary target label vectors (`0 = Legitimate`, `1 = Fraud`).
