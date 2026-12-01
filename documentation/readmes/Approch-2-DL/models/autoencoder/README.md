# Unsupervised Autoencoder Anomaly Checkpoint (`Approch-2-DL/models/autoencoder/`)

## 1. Directory Overview

Houses the trained PyTorch state dictionary for the **Unsupervised Reconstruction Autoencoder** trained exclusively on legitimate claims (`y = 0`) using MSE reconstruction error as an anomaly score (`95th` percentile cutoff = `0.1286`).

- **Checkpoint File:** `autoencoder_best.pt` (14,411 bytes, saved via validation MSE early stopping).
- **Architecture:** `Autoencoder` (`29 -> 32 -> 10 -> 32 -> 29`) in [`Approch-2-DL/scripts/dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py) (`2,599` trainable parameters).
- **Research Finding:** Achieves only `5.23%` PR-AUC (`2.99%` F1, `46.02%` ROC-AUC), empirically demonstrating that unsupervised reconstruction error fails on tabular healthcare fraud because fraudulent claims remain structurally plausible on demographic coordinates.
