# Baseline MLP Checkpoint (`Approch-2-DL/models/mlp/`)

## 1. Directory Overview

Houses the trained PyTorch state dictionary for the baseline Tabular Feedforward **`MLP` (`29 -> 64 -> 32 -> 1`)**.

- **Checkpoint File:** `mlp_best.pt` (19,873 bytes, selected at best validation Epoch 34).
- **Architecture:** `MLP` in [`Approch-2-DL/scripts/dl_common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py) (`4,033` trainable parameters, ReLU + Dropout `0.20`).
- **Test Performance (29-Feature Contract):** Accuracy `98.81%`, Precision `84.78%`, Recall `97.50%`, F1-Score `90.70%`, ROC-AUC `99.73%`, PR-AUC `95.38%`.
