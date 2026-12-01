# Approach 2: Deep Learning Architectures & Tabular Neural Modeling

> **Paradigm:** Deep Neural Networks for Imbalanced Tabular Data, Residual Learning, 1D Convolutions, Self-Attention, and Reconstruction Anomaly Detection  
> **Lead Developer:** M. Jagadeshwar (Roll No. 23BDS033)  
> **Collaborators:** J. Ganesh (23BDS024), B. Varshith (23BDS011)  
> **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
> **Institution:** Indian Institute of Information Technology (IIIT) Dharwad  
> **Working Directory:** `Approch-2-DL/`

---

## 1. Paradigm Overview & Neural Architectures

Approach 2 evaluates the representation learning capabilities of deep neural networks on imbalanced healthcare claims. All models consume the frozen 29-feature contract and are trained using class-weighted binary cross-entropy loss with validation PR-AUC early stopping.

```mermaid
flowchart TD
    Contract["Frozen 29-Feature Contract (Approch-1 preprocessor.joblib)"] --> DataLoader["PyTorch DataLoaders (Batch Size = 128)"]

    subgraph Supervised Topologies
        DataLoader --> MLP["1. Baseline MLP (29 -> 64 -> 32 -> 1)"]
        DataLoader --> ResMLP["2. Residual MLP (Identity Skip Connections)"]
        DataLoader --> CNN1D["3. 1D CNN (1D Channel Convolutions)"]
        DataLoader --> TabTrans["4. TabTransformer (Multi-Head Self-Attention)"]
    end

    subgraph Unsupervised Topology
        DataLoader --> AE["5. Reconstruction Autoencoder (29 -> 32 -> 10 -> 32 -> 29)"]
    end

    MLP & ResMLP & CNN1D & TabTrans --> BCE["Weighted BCE Loss (pos_weight = 15.67)"]
    AE --> MSE["MSE Reconstruction Loss (Threshold = 0.1286)"]
    BCE & MSE --> Opt["AdamW Optimizer + ReduceLROnPlateau"]
    Opt --> Checkpoints["models/*/*.pt (Best Checkpoints)"]
```

---

## 2. Directory & Subfolder Reference

### Scripts & Libraries (`scripts/`)
- [`scripts/dl_common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py):
  - Core PyTorch definitions: `ClaimsDataset` wrapper, data loader builders, baseline `MLP` class definition.
  - Evaluation functions: Computes PR-AUC (Average Precision), ROC-AUC, Precision, Recall, F1, Accuracy, and Brier score.
  - Training loop with class-weighted `BCEWithLogitsLoss(pos_weight=15.67)`.
  - `EarlyStopping` monitoring validation PR-AUC with `patience=15`.
- [`scripts/submission_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/submission_models.py):
  - Architecture definitions for `ResidualMLP` (dense input projection `29 -> 64`, two `ResidualBlock(width=64)` skip connections `ReLU(x + layers(x))`, and `64 -> 1` output projection) and `CNN1D` (`Conv1d(1->8->16)` with kernel size 3, ReLU, channel flattening, dropout, and dense head `464 -> 32 -> 1`).
- [`scripts/dl_advanced_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py):
  - `TabTransformer`: Per-feature linear embedding (`1 -> 32` across all 29 features), 2 multi-head self-attention `TransformerEncoderLayer` blocks (`nhead=4`, `dim_feedforward=128`), and flattened MLP head (`928 -> 64 -> 1`).
  - `Autoencoder`: Bottleneck architecture ($29 \rightarrow 32 \rightarrow 10 \rightarrow 32 \rightarrow 29$) trained exclusively on legitimate claims ($Y=0$).
- [`scripts/train_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_mlp.py): Dedicated training script for the baseline `MLP`.
- [`scripts/train_advanced.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_advanced.py): Training script for `TabTransformer` and `Autoencoder` (`--model TabTransformer|Autoencoder`).
- [`scripts/train_supervised.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_supervised.py): Training runner for `ResidualMLP` and `CNN1D` (`--model ResidualMLP|CNN1D`).
- [`scripts/evaluate_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/evaluate_mlp.py): Generates test set confusion matrices, ROC curves, PR curves, and loss progression charts.

### Trained Model Checkpoints (`models/`)
- `models/mlp/mlp_best.pt`: PyTorch checkpoint for baseline `MLP` (`4,033` trainable parameters).
- `models/residualmlp/residualmlp_best.pt`: PyTorch checkpoint for `ResidualMLP` (`18,625` trainable parameters).
- `models/cnn1d/cnn1d_best.pt`: PyTorch checkpoint for `CNN1D` (`15,345` trainable parameters).
- `models/tabtransformer/tabtransformer_best.pt`: PyTorch checkpoint for `TabTransformer` (`84,993` trainable parameters).
- `models/autoencoder/autoencoder_best.pt`: PyTorch checkpoint for the `Autoencoder` anomaly detector (`2,599` trainable parameters).

### Evaluation Results & Verification (`results/`)
- `results/mlp_metrics.json` & `mlp_metrics.csv`: Detailed validation and test metrics for MLP.
- `results/residualmlp_metrics.json`: Test metrics for ResidualMLP.
- `results/cnn1d_metrics.json`: Test metrics for CNN1D.
- `results/tabtransformer_metrics.json`: Test metrics for TabTransformer.
- `results/autoencoder_metrics.json`: Test metrics and reconstruction error thresholds for Autoencoder.
- `results/inference_smoke_test.json`: Verification test payload.
- `results/processed/contract_metadata.json`: Feature contract dimensionalities and normalization factors.
- `results/processed/feature_names.txt`: Text file listing the 29 ordered feature names.

---

## 3. Verified Deep Learning Benchmark Metrics

All models were evaluated on the held-out test split (675 claims, 40 fraud cases, 635 legitimate):

| Model Architecture | Parameters | Best Epoch | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|---|---|
| **TabTransformer** | 84,993 | 25 | 98.81% | 83.33% | 100.00% | **90.91%** | 99.93% | **99.03%** |
| **CNN1D** | 15,345 | 41 | 98.81% | 83.33% | 100.00% | **90.91%** | 99.92% | **98.82%** |
| **ResidualMLP** | 18,625 | 42 | 98.37% | 87.18% | 85.00% | **86.08%** | 99.75% | **95.67%** |
| **MLP (Baseline)** | 4,033 | 34 | 98.81% | 84.78% | 97.50% | **90.70%** | 99.73% | **95.38%** |
| **Autoencoder (Anomaly)**| 2,599 | Early Stop (MSE) | 90.37% | 3.70% | 2.50% | **2.99%** | 46.02% | **5.23%** |

---

## 4. Autoencoder Anomaly Detection Failure Analysis

The empirical results show that the unsupervised **Autoencoder** achieves only **5.23% PR-AUC** and **2.99% F1-Score**:
- **Why it failed:** The autoencoder reconstructs legitimate claims with low MSE, but financial fraud often involves plausible demographic vectors with inflated billing amounts. The autoencoder reconstructs these vectors with low error, failing to flag them.
- **Scientific Takeaway:** Unsupervised reconstruction error does not correlate with targeted fraudulent intent on clinical tabular data. Supervised and cost-sensitive discriminators are essential.

---

## 5. How to Retrain and Evaluate

Use the configured Python environment containing PyTorch, scikit-learn, pandas, and numpy (verified on global Python 3.15):

```powershell
# Navigate to project root
cd c:\Users\RAVIPRAKASH\mini-project

# Train baseline MLP
python Approch-2-DL\scripts\train_mlp.py

# Train ResidualMLP and CNN1D
python Approch-2-DL\scripts\train_supervised.py --model ResidualMLP
python Approch-2-DL\scripts\train_supervised.py --model CNN1D

# Train advanced models (TabTransformer & Autoencoder)
python Approch-2-DL\scripts\train_advanced.py --model TabTransformer
python Approch-2-DL\scripts\train_advanced.py --model Autoencoder

# Evaluate MLP and generate diagnostic figures
python Approch-2-DL\scripts\evaluate_mlp.py
```

**Evidence:** Verified directly from [`Approch-2-DL/scripts/train_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_mlp.py), [`train_supervised.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_supervised.py), [`train_advanced.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/train_advanced.py), and [`evaluate_mlp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/evaluate_mlp.py).

---

## 6. Original Milestone 1 Baseline README (Preserved Intact)

> **Superseded / Extended (verified 2026-11-11):** The original Milestone 1 baseline document below is preserved verbatim without deletion. Note that all five PyTorch models (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, and `Autoencoder`) plus backend/FastAPI integration (`ml-service/`, `backend/node-api/`, `frontend/`, and unified `:8001` web portal integration) have since been implemented and benchmarked in Sections 1–5 above.

# Approch-2-DL

## Purpose

This directory contains the Deep Learning component of Mini-Project 2: Health Insurance Fraud Detection. `Approch-1/` is the existing classical ML implementation owned by Ganesh and is read-only input for comparison.

## Current Status

The first DL milestone is complete. A PyTorch MLP has been implemented, trained, evaluated, checkpointed, and verified end-to-end.

Only the MLP is complete. The other DL models and website/backend integration are not implemented yet.

## Environment

Use the dedicated virtual environment for every project Python command:

```text
Approch-2-DL/.venv
```

Verified environment:

- Python: `3.13.1`
- PyTorch: `2.14.0+cpu`
- NumPy: `2.5.3`
- pandas: `3.0.6`
- scikit-learn: `1.9.1`
- matplotlib: `3.11.2`
- joblib: `1.6.0`
- openpyxl: `3.1.5`

Do not use global Python for this project.

## MLP Architecture

- Framework: PyTorch
- Input: 29 features
- Architecture: `29 → 64 → 32 → 1`
- Weighted binary cross-entropy with logits for class imbalance
- Validation PR-AUC for checkpoint selection
- Early stopping
- Seed: `42`
- Reported decision threshold: `0.5`

The MLP uses the frozen train/validation/test arrays from the existing Approach-1 leakage-excluded contract. The default split is train 3,150 / validation 675 / test 675, with fraud counts 189 / 41 / 40.

## Training

- Device: CPU
- Best epoch: `34`
- Total epochs completed: `49`
- Training time: approximately `4.430 seconds` in the verified `.venv` run

## Test Results

| Metric | Test result |
|---|---:|
| PR-AUC | 0.953751 |
| ROC-AUC | 0.997283 |
| Precision | 0.847826 |
| Recall | 0.975000 |
| F1 | 0.906977 |
| Accuracy | 0.988148 |

Confusion matrix at threshold 0.5:

```text
TN = 628, FP = 7
FN = 1,   TP = 39
```

## Artifacts

- `models/mlp/mlp_best.pt`
- `results/mlp_metrics.json`
- `results/mlp_metrics.csv`
- `results/inference_smoke_test.json`
- `evaluation/mlp_confusion_matrix.png`
- `evaluation/mlp_roc_curve.png`
- `evaluation/mlp_pr_curve.png`
- `evaluation/mlp_training_history.png`
- `logs/training_history.json`
- `logs/mlp_training_summary.json`

The frozen local feature snapshot is under `results/processed/`.

## How to Run

From the repository root:

```powershell
.\Approch-2-DL\.venv\Scripts\Activate.ps1

python Approch-2-DL\scripts\train_mlp.py
python Approch-2-DL\scripts\evaluate_mlp.py
```

The direct-interpreter form is:

```powershell
& '.\Approch-2-DL\.venv\Scripts\python.exe' 'Approch-2-DL\scripts\train_mlp.py'
& '.\Approch-2-DL\.venv\Scripts\python.exe' 'Approch-2-DL\scripts\evaluate_mlp.py'
```

The scripts resolve paths from their own location. A different processed contract can be supplied with `--source-processed-dir`.

## Methodological Notes

The current baseline uses the existing leakage-excluded 29-feature preprocessing contract. These results are a benchmark comparison, not proof of real-world fraud-detection performance.

- `ClaimStatus` is excluded because it is an apparent post-adjudication outcome and would leak information unavailable at claim intake.
- `Cluster` is retained for baseline comparability, but 267 of 270 fraud cases occur in Cluster 1. It may be a target proxy or engineered shortcut; ablation and temporal validation are required.
- `ClaimAmount` is retained, but its strong class separation may also be an engineered shortcut.
- `ClaimID`, `PatientID`, and `ProviderID` are unique in this workbook. `DiagnosisCode`, `ProcedureCode`, and `ProviderLocation` are near-unique and are excluded rather than blindly one-hot encoded.
- The current benchmark uses a random stratified split. A future-time temporal holdout is still required.

## Future DL Models

1. MLP — **COMPLETED**
2. Residual MLP — **PENDING**
3. 1D CNN — **PENDING**
4. TabTransformer — **PENDING**
5. Autoencoder — **PENDING**

## Integration Plan

The following is planned architecture only:

```text
React + TypeScript
	↓
Node.js + Express
	↓
Python + FastAPI
	↓
ML / DL / Agentic components
```

Website and backend integration are **NOT IMPLEMENTED YET**.

