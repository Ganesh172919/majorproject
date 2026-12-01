# 1D Convolutional Neural Network Checkpoint (`Approch-2-DL/models/cnn1d/`)

## 1. Directory Overview

Houses the trained PyTorch state dictionary for the **`CNN1D`** architecture treating the 29 engineered tabular features as a 1D sequential signal processed by two 1D convolution layers (`1 -> 8 -> 16`, kernel size 3, padding 1).

- **Checkpoint File:** `cnn1d_best.pt` (65,591 bytes, selected at validation Epoch 41).
- **Architecture:** `CNN1D` in [`Approch-2-DL/scripts/submission_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/submission_models.py) (`15,345` trainable parameters).
- **Test Performance (29-Feature Contract):** Accuracy `98.81%`, Precision `83.33%`, Recall `100.00%`, **F1-Score `90.91%`** (highest F1 among Approach 2 models), ROC-AUC `99.92%`, PR-AUC `98.82%`.
