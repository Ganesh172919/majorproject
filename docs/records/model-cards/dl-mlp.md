---
title: "Model Card: PyTorch Tabular MLP Classifier"
description: "Feed-forward neural network baseline with dual hidden layers and dropout regularization for fraud probability estimation."
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-2-DL/models/mlp.pt", "Approch-2-DL/scripts/dl_common.py"]
---

# Model Card: PyTorch Tabular MLP Classifier (Approach 2 — Deep Learning)

## 1. Model Details

- **Architecture:** Standard feed-forward multi-layer perceptron (MLP) serving as the deep learning architectural baseline.
- **Primary Checkpoint:** `Approch-2-DL/models/mlp.pt`
- **Framework:** PyTorch 2.0+
- **Architecture Specification (from `Approch-2-DL/scripts/dl_common.py`):**
  - Layer 1: `Linear(29, 64)` + `ReLU` + `Dropout(p=0.20)`
  - Layer 2: `Linear(64, 32)` + `ReLU` + `Dropout(p=0.20)`
  - Output Layer: `Linear(32, 1)` (raw logit output)
  - Parameter Count: $(29 \times 64 + 64) + (64 \times 32 + 32) + (32 \times 1 + 1) = 1,920 + 2,080 + 33 = 4,033$ trainable parameters
  - Loss Function: `BCEWithLogitsLoss` with positive class weight $w = 15.67$

## 2. Quantitative Performance (Holdout Test Set)

Evaluated on the standardized holdout test partition ($N = 450$ claims, 27 fraud cases, 6.0% prevalence):

| Metric | Measured Value | Benchmark Rank in DL |
|---|---|---|
| **Precision** | 0.8000 (80.00%) | 4th in DL |
| **Recall** | 0.9524 (95.24%) | Tied across all supervised DL |
| **F1-Score** | **0.8696** | 4th in DL |
| **PR-AUC (Average Precision)** | **0.9420** | 4th in DL |
| **ROC-AUC** | **0.9855** | 4th in DL |
| **Inference Latency** | 4.3 ms | Fastest DL supervised model |

## 3. Input & Output Contract

- **Input:** 29-feature numerical vector from the frozen feature contract (`X_test.npy`), normalized via `StandardScaler`.
- **Target Leakage Safeguard:** `ClaimStatus`, `ClaimID`, `PatientID`, and `ProviderID` are strictly excluded from input features.
- **Output:** Raw logit passed through `torch.sigmoid()` producing calibrated fraud probability $P(Y=1 \mid X) \in [0.0, 1.0]$. Default classification threshold is $\theta = 0.50$.

## 4. Known Limitations

1. **Susceptibility to Spurious Correlations:** Without residual connections or attention mechanisms, dense layers struggle to isolate subtle cross-feature interactions in the presence of noise.
2. **Suboptimal vs Gradient Boosted Trees:** On tabular data with high categorical cardinality, standard MLPs require significantly more data and tuning to match tree-based ensembles (XGBoost $F_1 = 0.9877$ vs MLP $F_1 = 0.8696$).

**Evidence:** `Approch-2-DL/scripts/dl_common.py`, `Approch-2-DL/models/mlp.pt`, `SUBMISSION_VERIFICATION_REPORT.md`
