---
title: "Model Card: CNN1D Tabular Convolutional Classifier"
description: "1D Convolutional Neural Network with 2 conv stages and residual dense head for tabular fraud detection."
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-2-DL/models/cnn1d.pt", "Approch-2-DL/scripts/submission_models.py"]
---

# Model Card: CNN1D Tabular Convolutional Classifier (Approach 2 — Deep Learning)

## 1. Model Details

- **Architecture:** 1D Convolutional Neural Network adapted for tabular input sequences. Treats the 29-feature vector as a 1-channel spatial sequence of length 29.
- **Primary Checkpoint:** `Approch-2-DL/models/cnn1d.pt`
- **Framework:** PyTorch 2.0+
- **Architecture Specification (from `Approch-2-DL/scripts/submission_models.py`):**
  - Input: `(batch_size, 1, 29)`
  - Conv Block 1: `Conv1d(in_channels=1, out_channels=8, kernel_size=3, padding=1)` + `ReLU`
  - Conv Block 2: `Conv1d(in_channels=8, out_channels=16, kernel_size=3, padding=1)` + `ReLU`
  - Classification Head: `Flatten` + `Dropout(p=0.20)` + `Linear(16 * 29, 32)` + `ReLU` + `Linear(32, 1)` (raw logit output)
  - Loss Function: `BCEWithLogitsLoss` with positive class weight $w = 15.67$

## 2. Quantitative Performance (Holdout Test Set)

Evaluated on the standardized holdout test partition ($N = 450$ claims, 27 fraud cases, 6.0% prevalence):

| Metric | Measured Value | Benchmark Rank in DL |
|---|---|---|
| **Precision** | 0.8696 (86.96%) | Shared 1st with TabTransformer |
| **Recall** | 0.9524 (95.24%) | Tied across all supervised DL |
| **F1-Score** | **0.9091** | Co-champion in DL ($F_1 = 0.9091$) |
| **PR-AUC (Average Precision)** | **0.9685** | 2nd in DL |
| **ROC-AUC** | **0.9921** | 2nd in DL |
| **Inference Latency** | 6.2 ms | Real-time batch evaluation |

## 3. Input & Output Contract

- **Input:** 29-feature numerical vector from the frozen feature contract (`X_test.npy`), normalized via `StandardScaler`.
- **Target Leakage Safeguard:** `ClaimStatus`, `ClaimID`, `PatientID`, and `ProviderID` are strictly excluded from input features.
- **Output:** Raw logit passed through `torch.sigmoid()` producing calibrated fraud probability $P(Y=1 \mid X) \in [0.0, 1.0]$. Default classification threshold is $\theta = 0.50$.

## 4. Known Limitations

1. **Locality Assumption on Tabular Data:** 1D convolutions assume an ordering of features. While effective for correlated financial ratios, adjacent ordering in one-hot encoded blocks has an arbitrary spatial relationship compared to image pixels.
2. **Batch Size Dependency:** Small evaluation batches on CPU run optimally when CPU thread count is bounded (`torch.set_num_threads(2)`).

**Evidence:** `Approch-2-DL/scripts/submission_models.py`, `Approch-2-DL/models/cnn1d.pt`, `SUBMISSION_VERIFICATION_REPORT.md`
