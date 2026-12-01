# Deep ResidualMLP Checkpoint (`Approch-2-DL/models/residualmlp/`)

## 1. Directory Overview

Houses the trained PyTorch state dictionary for the **`ResidualMLP`** neural network incorporating two `ResidualBlock(width=64)` skip connections `ReLU(x + layers(x))` with ReLU and Dropout `0.20`.

- **Checkpoint File:** `residualmlp_best.pt` (80,161 bytes, selected at validation Epoch 42).
- **Architecture:** `ResidualMLP` in [`Approch-2-DL/scripts/submission_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/submission_models.py) (`18,625` trainable parameters).
- **Test Performance (29-Feature Contract):** Accuracy `98.37%`, Precision `87.18%`, Recall `85.00%`, F1-Score `86.08%`, ROC-AUC `99.75%`, PR-AUC `95.67%`.
