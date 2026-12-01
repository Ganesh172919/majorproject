# Approach 2 Detailed File-by-File Technical Specification (`Approch-2-DL/`)

> **Lead Developer:** M. Jagadeshwar (Roll No. 23BDS033) · IIIT Dharwad · Adviser: Prof. Ramesh Athe  
> **Collaborators:** J. Ganesh (23BDS024), B. Varshith (23BDS011)  
> **Directory Scope:** `Approch-2-DL/` (all source scripts, dependency manifests, `.pt` checkpoints, split `.npy` tensors, metrics JSON/CSVs, training logs, diagnostic PNGs, and folder `README.md` files).

---

## 1. Root Documentation & Dependencies (`Approch-2-DL/`)

### [`Approch-2-DL/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/README.md) (`7,549` B)
- **Production & Research Role:** Component manual describing PyTorch neural architectures, frozen `29`-feature contract inheritance from Approach 1, class-weighted training commands, CPU evaluation latencies, and Autoencoder anomaly failure analysis.

### [`Approch-2-DL/requirements.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/requirements.txt) (`132` B)
- **Production Role:** Minimal PyTorch Deep Learning environment manifest (`torch`, `numpy`, `pandas`, `scikit-learn`, `matplotlib`) run inside the isolated `Approch-2-DL/.venv` Python environment (`DECISIONS.md` #3).

---

## 2. PyTorch Source Scripts (`Approch-2-DL/scripts/`)

*(Subdirectory guide: [`Approch-2-DL/scripts/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/README.md))*

### [`scripts/dl_common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py) (`6,292` B, `170` lines)
- **Exports:** `set_seed()`, `FraudDataset` (`__init__`, `__len__`, `__getitem__`), `MLP` (`__init__`, `forward`), `_validate_processed_directory()`, `load_frozen_contract()`, `calculate_metrics()`, `predict_probabilities()`.
- **Architecture & Contracts:**
  - `FraudDataset(Dataset)`: Casts NumPy split matrices to `torch.float32` tensors.
  - `load_frozen_contract()`: Validates and loads the `3,150 / 675 / 675` sample split (`29` features) from `results/processed/`, guaranteeing zero data leakage (`ClaimStatus` excluded).
  - `MLP(nn.Module)` (`4,033` trainable parameters):
    $$h_1 = \text{Dropout}_{0.2}\!\big(\text{ReLU}(\text{Linear}(29, 64))\big), \quad h_2 = \text{Dropout}_{0.2}\!\big(\text{ReLU}(\text{Linear}(64, 32))\big), \quad z = \text{Linear}(32, 1)$$
  - `predict_probabilities()`: Runs inference under `torch.inference_mode()` applying $\sigma(z)$ and measures batch wall-clock latency in milliseconds.
  - **Update (`2026-11-11`):** File on disk is `6,474` B (`173` lines); [`set_seed()`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py#L29-L38) now calls `torch.set_num_threads(2)` to keep CPU tabular inference responsive alongside the demo server.

### [`scripts/submission_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/submission_models.py) (`1,282` B, `30` lines)
- **Exports:** `ResidualBlock`, `ResidualMLP`, `CNN1D`, `make_model()`.
- **Neural Architectures & Research Role:**
  - `ResidualBlock`: Computes $\text{ReLU}(x + W_2(\text{Dropout}_{0.2}(\text{ReLU}(W_1 x + b_1))) + b_2)$ at `width=64`.
  - `ResidualMLP` (`18,625` parameters): Input projection `29 -> 64`, 2 stacked `ResidualBlock(64)` layers, and linear head `64 -> 1`.
  - `CNN1D` (`15,345` parameters): Treats the 29-feature vector as a 1D spatial signal (`Conv1d(1 -> 8, k=3, pad=1)` $\rightarrow$ `ReLU` $\rightarrow$ `Conv1d(8 -> 16, k=3, pad=1)` $\rightarrow$ `ReLU` $\rightarrow$ `Flatten(464)` $\rightarrow$ `Dropout(0.2)` $\rightarrow$ `Linear(464 -> 32)` $\rightarrow$ `ReLU` $\rightarrow$ `Linear(32 -> 1)`). Shared directly with `submission/` and `ml-service/`.

### [`scripts/dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py) (`4,575` B, `116` lines)
- **Exports:** `TabTransformer` (`__init__`, `forward`), `Autoencoder` (`__init__`, `forward`, `reconstruction_error`, `fit_threshold`, `predict_logit`).
- **Neural Architectures & Research Role:**
  - `TabTransformer` (`84,993` parameters): Linearly embeds each scalar feature (`1 -> 32`) into a $29 \times 32$ token matrix processed by 2 `TransformerEncoderLayer` blocks (`d_model=32`, `nhead=4`, `dim_feedforward=128`, `dropout=0.1`) followed by flattened head `928 -> 64 -> 1`. Achieves the highest DL Test PR-AUC (`99.03%`, ROC-AUC `99.93%`, F1 `90.91%`, `best_epoch=25`).
  - `Autoencoder` (`2,599` parameters): Bottleneck symmetric architecture (`29 -> 32 (ReLU) -> 10 -> 32 (ReLU) -> 29`). Computes per-sample MSE reconstruction error and fits a 95th-percentile threshold (`0.1286`) strictly on normal (`y=0`) validation claims.

### [`scripts/train_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_mlp.py) (`5,384` B, `153` lines)
- **Exports:** `parse_args()`, `main()`.
- **Training Protocol:** Uses CLI flags (`--epochs 100`, `--batch-size 128`, `--learning-rate 1e-3`, `--patience 15`, `--seed 42`), `AdamW` (`weight_decay=1e-4`), class-imbalance `BCEWithLogitsLoss(pos_weight=negative_count/positive_count)`, and early stopping on validation PR-AUC. Saves `models/mlp/mlp_best.pt` (best epoch `34`), `logs/mlp_training_summary.json`, and `logs/training_history.json`.

### [`scripts/train_supervised.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_supervised.py) (`6,452` B, `173` lines)
- **Exports:** `parse_args()`, `main()`.
- **Training Protocol:** CLI trainer (`--model ResidualMLP | CNN1D`) executing identical frozen-contract weighted-BCE training with early stopping on validation PR-AUC. Emits `models/{residualmlp,cnn1d}/*_best.pt` and `results/{residualmlp,cnn1d}_metrics.json`.

### [`scripts/train_advanced.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_advanced.py) (`12,292` B, `302` lines)
- **Role:** Automated trainer for `TabTransformer` (supervised weighted BCE, best epoch `25`) and `Autoencoder` (unsupervised MSE minimization strictly on legitimate claims $Y=0$, fitting validation 95th-percentile cutoff `0.1286`). Emits `models/{tabtransformer,autoencoder}/*_best.pt` and `results/{tabtransformer,autoencoder}_metrics.json`.

### [`scripts/evaluate_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/evaluate_mlp.py) (`6,228` B, `146` lines)
- **Exports:** `parse_args()`, `save_metric_table()`, `main()`.
- **Production & Research Role:** Reloads `models/mlp/mlp_best.pt` on CPU, computes val/test metrics + per-sample inference speed, records methodological notes excluding `ClaimStatus` and unique identifiers, writes `results/mlp_metrics.{json,csv}`, and renders `evaluation/mlp_{confusion_matrix,roc_curve,pr_curve,training_history}.png`.

---

## 3. Saved Checkpoints (`Approch-2-DL/models/`)

*(Subdirectory guide: [`Approch-2-DL/models/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/models/README.md))*

| Checkpoint Path | File Size | Parameters | Saved Metadata & Role |
|---|---|---|---|
| `models/mlp/mlp_best.pt` | `19,873` B | `4,033` | State dict (`best_epoch=34`), `input_dim=29`, `feature_contract`; baseline feedforward classifier. |
| `models/residualmlp/residualmlp_best.pt` | `80,161` B | `18,625` | State dict (`best_epoch=42`); skip-connection residual MLP achieving `85.00%` test recall, `87.18%` precision, `86.08%` F1, `95.67%` PR-AUC. |
| `models/cnn1d/cnn1d_best.pt` | `65,591` B | `15,345` | State dict (`best_epoch=41`); 1D convolutional tabular extractor achieving peak DL F1 (`90.91%`). |
| `models/tabtransformer/tabtransformer_best.pt` | `351,993` B | `84,993` | State dict (`best_epoch=25`); multi-head self-attention model achieving peak DL Test PR-AUC (`99.03%`, F1 `90.91%`). |
| `models/autoencoder/autoencoder_best.pt` | `14,411` B | `2,599` | State dict + fitted 95th-percentile MSE anomaly cutoff (`threshold=0.1286`). |

---

## 4. Empirical Results & Frozen Contract Tensors (`Approch-2-DL/results/`)

*(Subdirectory guides: [`Approch-2-DL/results/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/README.md), [`Approch-2-DL/results/processed/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/processed/README.md))*

### Held-Out Test Benchmarks (`results/*_metrics.json` & `mlp_metrics.csv`)
| Artifact Path | File Size | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC | Test PR-AUC | CPU Inference Latency |
|---|---|---|---|---|---|---|---|---|
| `results/mlp_metrics.json` & `mlp_metrics.csv` | - | `98.81%` | `84.78%` | `97.50%` | `90.70%` | `99.73%` | `95.38%` | `0.6025 ms` (`0.0009 ms/sample`) |
| `results/residualmlp_metrics.json` | `1,619` B | `98.37%` | `87.18%` | `85.00%` | `86.08%` | `99.75%` | `95.67%` | `0.9010 ms` (`0.0013 ms/sample`) |
| `results/cnn1d_metrics.json` | - | `98.81%` | `83.33%` | `100.00%` | **`90.91%`** | `99.92%` | `98.82%` | `2.9877 ms` (`0.0044 ms/sample`) |
| `results/tabtransformer_metrics.json` | `1,621` B | `98.81%` | `83.33%` | `100.00%` | **`90.91%`** | **`99.93%`** | **`99.03%`** | `95.6525 ms` (`0.1417 ms/sample`) |
| `results/autoencoder_metrics.json` | `1,969` B | `90.37%` | `3.70%` | `2.50%` | `2.99%` | `46.02%` | `5.23%` | `0.4981 ms` (`0.0007 ms/sample`), threshold `0.1286` |

### Inference Smoke Check & Frozen Split Tensors
- [`results/inference_smoke_test.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/inference_smoke_test.json) (`155` B, `9` lines): Verifies deterministic single-claim forward pass (`input_shape: [1, 29]`, `probability_fraud: 0.9615`, `prediction: "Fraud"`, `inference_ms: 0.1827`).
- [`results/processed/contract_metadata.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/processed/contract_metadata.json) (`1,323` B): Records exact source path, feature dimensionality (`29`), split cardinalities, and provenance hashes.
- [`results/processed/feature_names.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/processed/feature_names.txt) (`703` B): Ordered list of the `29` engineered columns consumed by all PyTorch networks and `ml-service`.
- **Frozen NumPy Split Matrices (`results/processed/*.npy`):** `X_train.npy` (`730,928` B, `3150x29`), `y_train.npy` (`25,328` B), `X_val.npy` (`156,728` B, `675x29`), `y_val.npy` (`5,528` B), `X_test.npy` (`156,728` B, `675x29`), `y_test.npy` (`5,528` B).

---

## 5. Training Logs & Diagnostic Figures (`Approch-2-DL/logs/`, `evaluation/`)

*(Subdirectory guides: [`Approch-2-DL/logs/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/logs/README.md), [`Approch-2-DL/evaluation/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/evaluation/README.md))*

- [`logs/mlp_training_summary.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/logs/mlp_training_summary.json) (`429` B, `17` lines): Baseline MLP training telemetry (`49` / `100` epochs before early stopping, best epoch `34`, best validation PR-AUC `0.9782`, `4.43s` CPU wall-clock time, `seed=42`, `batch_size=128`, `lr=0.001`).
- [`logs/training_history.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/logs/training_history.json) (`10,000` B, `394` lines): Full epoch-by-epoch trace (`train_loss`, `val_pr_auc`, `val_roc_auc`, `val_f1`) for epochs `1` through `49`.
- **Evaluation Charts (`Approch-2-DL/evaluation/`):**
  - `mlp_confusion_matrix.png` (`27,419` B): Held-out test confusion matrix (`TN=628, FP=7, FN=1, TP=39`).
  - `mlp_pr_curve.png` (`31,091` B): Precision-Recall curve (`AP=0.9538`).
  - `mlp_roc_curve.png` (`32,117` B): ROC curve (`AUC=0.9973`).
  - `mlp_training_history.png` (`35,686` B): Dual-panel training loss and validation PR-AUC/ROC-AUC convergence curves.

> [!NOTE]
> **Docstring & Size Sync (`2026-11-11`):** [`Approch-2-DL/scripts/dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py) is `4,705` B (`117` lines); [`Autoencoder.predict_logit()`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py#L107-L117) clarifies that the optional pseudo-logit `(errors - self.threshold) * 10.0` is a threshold-centered decision margin rather than the canonical MSE training objective or a calibrated probability.

**Evidence:** `Approch-2-DL/scripts/dl_common.py`, `Approch-2-DL/scripts/dl_advanced_models.py`, `Approch-2-DL/scripts/submission_models.py`, `Approch-2-DL/results/processed/contract_metadata.json`, `Approch-2-DL/results/processed/feature_names.txt`.
