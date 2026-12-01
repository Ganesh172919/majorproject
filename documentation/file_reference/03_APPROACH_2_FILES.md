# 03 · Approach 2: Deep Learning Neural Architectures (`Approch-2-DL/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `35` non-`.md` files** and linking to all **relocated directory `README.md` files** under [`documentation/readmes/Approch-2-DL/`](../readmes/Approch-2-DL/README.md).
>
> **Authorship & Architectural Design:** Lead author M. Jagadeshwar (`23BDS033`). Implements 5 PyTorch neural architectures (MLP, ResidualMLP, CNN1D, TabTransformer, and Autoencoder) consuming the exact frozen **29-feature baseline contract** from Approach 1 (`Approch-1/data/processed/`) with zero post-adjudication target leakage.

---

## 1. Subsystem File Inventory & Directory Structure

| Subdirectory / Category | Non-`.md` Files | Relocated `.md` Files | Responsibilities & Contents |
|---|---:|---:|---|
| Root & Manifest | 1 | 2 READMEs | `requirements.txt` (torch, scikit-learn, numpy, pandas); relocated `README.md`, `documentation/README.md` |
| Scripts (`Approch-2-DL/scripts/`) | 7 | 1 README | `dl_common.py`, `submission_models.py`, `dl_advanced_models.py`, `train_mlp.py`, `train_supervised.py`, `train_advanced.py`, `evaluate_mlp.py` |
| Model Checkpoints (`models/*/*.pt`) | 5 | 6 READMEs | Serialized PyTorch state dictionaries: `mlp_best.pt`, `residualmlp_best.pt`, `cnn1d_best.pt`, `tabtransformer_best.pt`, `autoencoder_best.pt` |
| Processed Contract Data (`results/processed/`) | 8 | 1 README | Frozen NumPy split matrices (`X_train.npy`, `X_val.npy`, `X_test.npy`, `y_train.npy`, `y_val.npy`, `y_test.npy`), `feature_names.txt`, `contract_metadata.json` |
| Empirical Metrics (`results/`) | 7 | 1 README | Test evaluation JSON files: `mlp_metrics.json`, `residualmlp_metrics.json`, `cnn1d_metrics.json`, `tabtransformer_metrics.json`, `autoencoder_metrics.json`, `mlp_metrics.csv`, `inference_smoke_test.json` |
| Training History & Logs (`logs/`) | 3 | 1 README | `mlp_training_summary.json`, `training_history.json`, `submission_training.log` |
| Diagnostic Plots (`evaluation/`) | 4 | 1 README | High-resolution PNGs: `mlp_confusion_matrix.png`, `mlp_pr_curve.png`, `mlp_roc_curve.png`, `mlp_training_history.png` |
| **Total Subsystem** | **35** | **13** | **48 total files accounted for** |

---

## 2. Environment & Dependency Specifications

### `Approch-2-DL/requirements.txt` (`132` bytes · `7` lines)
- Pins deep learning and numerical packages:
  - `numpy>=1.24` (tensor manipulation and matrix operations)
  - `pandas>=2.0` (feature frame loading)
  - `openpyxl>=3.1` (workbook ingestion)
  - `scikit-learn>=1.3` (metric computations, PR curves, threshold finding)
  - `matplotlib>=3.7` (loss and ROC/PR visualization generation)
  - `torch>=2.0` (PyTorch core engine, autograd, layers, optimizers)

---

## 3. Deep Learning Architecture Zoo & Scripts (`Approch-2-DL/scripts/` — `7` Files)

### `Approch-2-DL/scripts/dl_common.py` (`6,474` bytes · `173` lines)
- **Role:** Shared PyTorch utilities, dataset loaders, seed managers, and evaluation metric calculators.
- **Constants:**
  - `EXPECTED_FEATURE_COUNT = 29`: Enforces exact feature dimension matching Approach 1 baseline.
  - `SPLIT_NAMES = ('train', 'val', 'test')`: Standard split identifiers.
- **Classes:**
  - `FraudDataset(torch.utils.data.Dataset)`:
    - `__init__(self, features: np.ndarray, labels: np.ndarray)`: Converts NumPy arrays into `torch.float32` tensors.
    - `__len__(self) -> int`: Returns sample count.
    - `__getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]`: Returns `(x_tensor, y_tensor)` pair.
  - `MLP(nn.Module)`:
    - Feedforward neural network architecture:
      - Layer 1: `nn.Linear(29, 64)` -> `nn.ReLU()` -> `nn.Dropout(0.2)`
      - Layer 2: `nn.Linear(64, 32)` -> `nn.ReLU()` -> `nn.Dropout(0.2)`
      - Layer 3: `nn.Linear(32, 1)`
    - Total trainable parameters: `4,033`.
    - Returns unnormalized logit (for use with `nn.BCEWithLogitsLoss`).
- **Functions:**
  - `set_seed(seed=42)`: Sets deterministic seeds for `random`, `np.random`, `torch.manual_seed`, `torch.cuda.manual_seed_all`, and configures `torch.backends.cudnn.deterministic = True`.
  - `_validate_processed_directory(processed_dir)`: Validates existence and shapes of `X_train.npy` (3,150 x 29), `X_val.npy` (675 x 29), `X_test.npy` (675 x 29), and corresponding `y_*.npy` labels.
  - `load_frozen_contract(source_dir, destination_dir)`: Copies and verifies Approach 1 preprocessed arrays to prevent train/test contamination.
  - `calculate_metrics(targets: np.ndarray, probabilities: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]`: Computes Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, confusion matrix, false positives, false negatives, and inference latency per sample.
  - `predict_probabilities(model: nn.Module, features: np.ndarray, device: str = 'cpu') -> np.ndarray`: Evaluates model under `torch.inference_mode()` with `torch.sigmoid` activation.

### `Approch-2-DL/scripts/submission_models.py` (`1,282` bytes · `30` lines)
- **Role:** Fast, pure-PyTorch architectures optimized for deployment and submission benchmarking.
- **Classes:**
  - `ResidualBlock(nn.Module)`:
    - Structure: `Linear(64, 64)` -> `ReLU()` -> `Linear(64, 64)`.
    - Skip Connection: `forward(x) = x + block(x)`. Mitigates vanishing gradients during tabular deep learning.
  - `ResidualMLP(nn.Module)`:
    - Input projection: `Linear(input_dim, 64)` -> `ReLU()`.
    - 2 sequential `ResidualBlock` modules.
    - Output head: `Linear(64, 1)`.
    - Total parameters on 29 inputs: `18,625`.
  - `CNN1D(nn.Module)`:
    - Reshapes 29 tabular features into 1D sequence tensor `(batch, 1, 29)`.
    - Conv Layer 1: `nn.Conv1d(in_channels=1, out_channels=8, kernel_size=3, padding=1)` -> `ReLU()`.
    - Conv Layer 2: `nn.Conv1d(in_channels=8, out_channels=16, kernel_size=3, padding=1)` -> `ReLU()`.
    - Flatten to `16 * 29 = 464` feature dimensions.
    - Classification Head: `Linear(464, 32)` -> `ReLU()` -> `Linear(32, 1)`.
    - Total parameters on 29 inputs: `15,345`.
  - `make_model(name: str, input_dim: int) -> nn.Module`: Factory mapping string names (`"MLP"`, `"ResidualMLP"`, `"CNN1D"`) to instantiated PyTorch modules.

### `Approch-2-DL/scripts/dl_advanced_models.py` (`4,705` bytes · `117` lines)
- **Role:** Advanced neural paradigms: self-attention tabular transformer and unsupervised anomaly detection autoencoder.
- **Classes:**
  - `TabTransformer(nn.Module)`:
    - Per-feature linear projection: projects each feature scalar to `embed_dim=32` via `nn.Linear(1, 32)`.
    - Transformer Stack: 2-layer `TransformerEncoder` (`d_model=32`, `nhead=4`, `dim_feedforward=128`, `dropout=0.1`).
    - Multi-Head Attention: Computes cross-feature relational attention between clinical attributes (e.g., relationship between `ProviderSpecialty` and `ClaimAmount`).
    - Head: Flattens attended embeddings `(29 * 32 = 928)` -> `Linear(928, 64)` -> `ReLU()` -> `Linear(64, 1)`.
    - Total parameters: `72,705`.
  - `Autoencoder(nn.Module)`:
    - Unsupervised reconstruction-based anomaly detector.
    - Encoder: `Linear(29, 32)` -> `ReLU()` -> `Linear(32, 10)` (compresses 29 dimensions into 10-dimensional latent manifold).
    - Decoder: `Linear(10, 32)` -> `ReLU()` -> `Linear(32, 29)` (reconstructs input).
    - Loss & Anomaly Metric: Mean Squared Error `((x - x_hat) ** 2).mean(dim=1)`. Higher reconstruction error indicates atypical claim patterns.
    - Total parameters: `2,633`.

### `Approch-2-DL/scripts/train_mlp.py` (`5,384` bytes · `145` lines)
- **Role:** Training pipeline for baseline `MLP`.
- **Training Configuration:**
  - Optimizer: `AdamW(lr=1e-3, weight_decay=1e-4)`.
  - Loss Function: `nn.BCEWithLogitsLoss(pos_weight=torch.tensor((4230-270)/270 = 14.67))`.
  - Batch Size: `128`.
  - Max Epochs: `100` with early stopping patience of `15` epochs monitoring validation PR-AUC.
  - Outputs: Saves best checkpoint to `models/mlp/mlp_best.pt`, training metrics to `results/mlp_metrics.json`, and training curves to `logs/mlp_training_summary.json`.

### `Approch-2-DL/scripts/train_supervised.py` (`6,452` bytes · `173` lines)
- **Role:** CLI training orchestrator for `ResidualMLP` and `CNN1D`.
- **CLI Options:** `--model {ResidualMLP, CNN1D}`, `--epochs`, `--batch-size`, `--learning-rate`, `--patience`, `--seed`.
- Tracks best validation PR-AUC, automatically serializes optimal weights to `models/<model>/<model>_best.pt`, and exports full metric payloads.

### `Approch-2-DL/scripts/train_advanced.py` (`12,292` bytes · `318` lines)
- **Role:** Trains `TabTransformer` and `Autoencoder`.
- **TabTransformer Pipeline:** Trains with learning rate `5e-4`, cosine annealing learning rate scheduler, and gradient clipping at `1.0`.
- **Autoencoder Pipeline:** Unsupervised training using `MSELoss` solely on legitimate claims (`y=0`) to establish a normal clinical baseline; then calibrates anomaly threshold on validation split.

### `Approch-2-DL/scripts/evaluate_mlp.py` (`6,228` bytes · `165` lines)
- **Role:** Comprehensive test evaluation script across all trained deep learning checkpoints.
- Evaluates test set (675 claims: 635 Legitimate, 40 Fraud) reporting precision-recall curves, optimal decision thresholds, confusion matrix quadrants, and latency measurements. Exports summary comparison table to `results/mlp_metrics.csv`.

---

## 4. Empirical Test Benchmark Metrics & Performance Comparison

All models evaluated on identical frozen test split (`n=675`, `40` Fraud / `635` Legitimate, prevalence `5.93%`):

| Model Architecture | Parameters | Test Accuracy | Test Precision | Test Recall | Test F1-Score | Test ROC-AUC | Test PR-AUC | Key Clinical Characteristic |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **TabTransformer** | 72,705 | **0.9881** | 0.8333 | **1.0000** | **0.9091** | **0.9993** | **0.9903** | Highest PR-AUC; cross-feature attention; 100% recall |
| **CNN1D** | 15,345 | **0.9881** | 0.8333 | **1.0000** | **0.9091** | 0.9992 | 0.9882 | 100% fraud recall; compact 15K parameters |
| **MLP (Baseline)** | 4,033 | **0.9881** | 0.8478 | 0.9750 | 0.9070 | 0.9973 | 0.9538 | Balanced precision/recall; only 1 missed fraud claim |
| **ResidualMLP** | 18,625 | 0.9837 | **0.8718** | 0.8500 | 0.8608 | 0.9975 | 0.9567 | Highest precision (0.8718); lowest false alarm rate |
| **Autoencoder** | 2,633 | 0.9037 | 0.0370 | 0.0250 | 0.0299 | 0.4602 | 0.0523 | Unsupervised baseline; proves supervised signals required |

---

## 5. Model Checkpoints & Serialized Artifacts (`Approch-2-DL/models/`)

Each subfolder contains the verified PyTorch state checkpoint (`.pt`):
- `models/mlp/mlp_best.pt` (`20,625` B): Layer weights and biases for 3-layer MLP (`input_dim=29`).
- `models/residualmlp/residualmlp_best.pt` (`79,249` B): Layer weights for input projection, 2 residual blocks, and linear head.
- `models/cnn1d/cnn1d_best.pt` (`66,129` B): Conv1d weights, biases, and dense classifier head weights.
- `models/tabtransformer/tabtransformer_best.pt` (`296,897` B): Embedding weights, multi-head attention projection matrices, feedforward weights.
- `models/autoencoder/autoencoder_best.pt` (`14,241` B): Encoder and decoder weights plus calibrated reconstruction error threshold.

---

**Navigation:** [← 02 Approach 1 ML](02_APPROACH_1_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [04 Approach 3 Agentic →](04_APPROACH_3_FILES.md)
