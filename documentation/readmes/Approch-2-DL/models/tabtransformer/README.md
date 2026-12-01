# TabTransformer Checkpoint (`Approch-2-DL/models/tabtransformer/`)

## 1. Directory Overview

Houses the trained PyTorch state dictionary for the **`TabTransformer`** self-attention architecture projecting all 29 features individually (`1 -> 32`) into a sequence processed by 2 `TransformerEncoderLayer` blocks (`nhead=4`, `dim_feedforward=128`).

- **Checkpoint File:** `tabtransformer_best.pt` (351,993 bytes, selected at validation Epoch 25).
- **Architecture:** `TabTransformer` in [`Approch-2-DL/scripts/dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py) (`84,993` trainable parameters, multi-head self-attention layers).
- **Test Performance (29-Feature Contract):** Accuracy `98.81%`, Precision `83.33%`, Recall `100.00%`, F1-Score `90.91%`, **ROC-AUC `99.93%`**, **PR-AUC `99.03%`** (highest ROC-AUC/PR-AUC among Approach 2 models).
