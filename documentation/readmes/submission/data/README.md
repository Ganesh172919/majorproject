# Experimental Split Manifests & Tensors (`submission/data/`)

## 1. Directory Overview

This directory contains exact row-level split manifests and preprocessed `float32`/`int64` NumPy feature/target tensors (`28` data files total) guaranteeing deterministic reproducibility across all four experimental regimes.

---

## 2. File Inventory

### Split Index Manifests (`*_split_manifest.csv`)
- `baseline_split_manifest.csv`: Stratified random 70/15/15 partition (`seed=42`) using the original 29-feature baseline contract.
- `intake_split_manifest.csv`: Identical partition evaluated under the 28-feature intake contract (excluding `Cluster`).
- `no_amount_split_manifest.csv`: Partition evaluated under the 27-feature ablation contract (excluding `Cluster` and `ClaimAmount`).
- `temporal_split_manifest.csv`: Chronological 70/15/15 split ordered strictly by `ClaimDate`, ensuring zero temporal look-ahead leakage.

### Preprocessed Feature & Target Arrays (`*_X_{split}.npy`, `*_y_{split}.npy`)
Each of the 4 regimes (`baseline`, `intake`, `no_amount`, `temporal`) persists 6 binary NumPy tensor files:
- `{regime}_X_train.npy`, `{regime}_X_val.npy`, `{regime}_X_test.npy` (`3,150` / `675` / `675` rows by `29`, `28`, `27`, or `28` columns)
- `{regime}_y_train.npy`, `{regime}_y_val.npy`, `{regime}_y_test.npy` (binary fraud labels matching the split rows)
