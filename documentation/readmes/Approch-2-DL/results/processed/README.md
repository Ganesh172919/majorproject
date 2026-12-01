# Synchronized Processed Feature Tensors (`Approch-2-DL/results/processed/`)

## 1. Directory Overview

Contains exact synchronized copies of the Approach 1 frozen **29-feature** numpy tensor splits (`float32` / `int64`) alongside `contract_metadata.json` for isolated Approach 2 neural training without cross-folder path coupling.

---

## 2. File-by-File Inventory

- [`contract_metadata.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/processed/contract_metadata.json) (1,323 B): Schema metadata specifying the 29 ordered features, `split_sizes` (`train: 3,150`, `val: 675`, `test: 675`), `fraud_counts` (`train: 189`, `val: 41`, `test: 40`), and `leakage_excluded: ["ClaimStatus"]`.
- `feature_names.txt` (703 B): Exact 29-feature line-by-line contract matching `Approch-1/data/processed/feature_names.txt`.
- `X_train.npy` (730,928 B), `X_val.npy` (156,728 B), `X_test.npy` (156,728 B): Standardized 29-column input feature matrices.
- `y_train.npy` (25,328 B), `y_val.npy` (5,528 B), `y_test.npy` (5,528 B): Binary ground-truth target arrays.
