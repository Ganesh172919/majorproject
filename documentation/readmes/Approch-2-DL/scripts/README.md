# Approach 2 Deep Learning Scripts (`Approch-2-DL/scripts/`)

## 1. Directory Overview

This directory contains the PyTorch source code for all 5 neural architectures, custom datasets, training pipelines, early stopping handlers, and evaluation routines.

---

## 2. File-by-File Technical Reference

### [`dl_common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py)
- **Role:** Core shared PyTorch utilities and baseline feedforward neural network.
- **Classes & Functions:**
  - `FraudDataset(Dataset)`: PyTorch dataset wrapping NumPy arrays $(X, y)$. Converts inputs to `torch.float32`.
  - `load_frozen_contract()`: Copies and loads the synchronized 29-feature NumPy split contract (`X_train.npy`, `y_train.npy`, etc.) into `results/processed/`.
  - `MLP(nn.Module)`: Baseline feedforward network ($29 \rightarrow 64 \rightarrow 32 \rightarrow 1$) with `ReLU` and `Dropout(0.20)` (`4,033` trainable parameters).
  - `calculate_metrics(y_true, y_probs, threshold=0.5)`: Computes PR-AUC (Average Precision), ROC-AUC, Precision, Recall, F1, Accuracy, and confusion matrix.
  - `predict_probabilities()`: Runs batched inference returning sigmoid probabilities and inference timing under `torch.inference_mode()`.

### [`submission_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/submission_models.py)
- **Role:** Supervised tabular neural architectures shared with the submission pipeline.
- **Classes:**
  - `ResidualBlock(nn.Module)`: Implements $\text{ReLU}(x + \mathcal{F}(x))$ with two linear layers (`width=64`), ReLU, and `Dropout(0.20)`.
  - `ResidualMLP(nn.Module)`: Dense input projection (`29 -> 64`) followed by 2 `ResidualBlock` modules and output head (`64 -> 1`, `18,625` parameters).
  - `CNN1D(nn.Module)`: 1D convolutional network (`Conv1d(1->8)` and `Conv1d(8->16)`, kernel size 3, padding 1), ReLU, flattening, `Dropout(0.20)`, and dense head (`464 -> 32 -> 1`, `15,345` parameters).

### [`dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py)
- **Role:** Implementations of self-attention and unsupervised anomaly detection.
- **Classes:**
  - `TabTransformer(nn.Module)`: Per-feature linear projection (`1 -> 32` across all 29 features), 2 `TransformerEncoderLayer` blocks (`nhead=4`, `dim_feedforward=128`, `dropout=0.1`), and flattened MLP head (`928 -> 64 -> 1`, `84,993` parameters).
  - `Autoencoder(nn.Module)`: Bottleneck architecture ($29 \rightarrow 32 \rightarrow 10 \rightarrow 32 \rightarrow 29$, `2,599` parameters) trained with MSE loss on legitimate claims ($Y=0$) to score reconstruction anomalies against the 95th percentile cutoff ($\tau = 0.1286$).

### Training & Evaluation Pipelines
- [`train_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_mlp.py): Dedicated training script for baseline `MLP` using `BCEWithLogitsLoss(pos_weight=15.67)` and validation PR-AUC early stopping (`patience=15`).
- [`train_advanced.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_advanced.py): Trains `TabTransformer` or `Autoencoder` (`--model TabTransformer|Autoencoder`).
- [`train_supervised.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_supervised.py): Trains `ResidualMLP` or `CNN1D` (`--model ResidualMLP|CNN1D`).
- [`evaluate_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/evaluate_mlp.py): Evaluates checkpoints and generates confusion matrices and ROC/PR curves.

> [!NOTE]
> **Runtime & Docstring Sync (Verified 2026-11-11):**
> - [`dl_common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py) (`set_seed`) pins `torch.set_num_threads(2)` alongside deterministic NumPy/PyTorch seeds to keep local CPU thread contention bounded.
> - [`dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py) documents in `Autoencoder.predict_logit()` that canonical training minimizes legitimate-only MSE reconstruction error and fits the operating threshold on legitimate validation reconstruction errors (`score_is_calibrated = False`).
