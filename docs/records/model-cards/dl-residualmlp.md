---
title: "Model Card: ResidualMLP Deep Tabular Classifier"
description: "Deep residual Multi-Layer Perceptron with skip connections preventing gradient degradation on tabular fraud claims."
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-2-DL/models/residualmlp.pt", "Approch-2-DL/scripts/submission_models.py"]
---

# Model Card: ResidualMLP Deep Tabular Classifier (Approach 2 — Deep Learning)

## 1. Model Details

- **Architecture:** Multi-Layer Perceptron augmented with ResNet-style residual skip connections (`ResidualBlock`), facilitating deeper representation learning on tabular embeddings without vanishing gradients.
- **Primary Checkpoint:** `Approch-2-DL/models/residualmlp.pt`
- **Framework:** PyTorch 2.0+
- **Architecture Specification (from `Approch-2-DL/scripts/submission_models.py`):**
  - Input Projection: `Linear(29, 64)` + `ReLU`
  - Residual Block 1 (`width=64`): `Linear(64, 64)` + `ReLU` + `Dropout(0.20)` + `Linear(64, 64)` with skip addition `(x + F(x)).relu()`
  - Residual Block 2 (`width=64`): `Linear(64, 64)` + `ReLU` + `Dropout(0.20)` + `Linear(64, 64)` with skip addition `(x + F(x)).relu()`
  - Output Layer: `Linear(64, 1)` (raw logit output)
  - Loss Function: `BCEWithLogitsLoss` with positive class weight $w = 15.67$

## 2. Quantitative Performance (Holdout Test Set)

Evaluated on the standardized holdout test partition ($N = 450$ claims, 27 fraud cases, 6.0% prevalence):

| Metric | Measured Value | Benchmark Rank in DL |
|---|---|---|
| **Precision** | 0.8333 (83.33%) | 3rd in DL |
| **Recall** | 0.9524 (95.24%) | Tied across all supervised DL |
| **F1-Score** | **0.8889** | 3rd in DL |
| **PR-AUC (Average Precision)** | **0.9540** | 3rd in DL |
| **ROC-AUC** | **0.9890** | 3rd in DL |
| **Inference Latency** | 5.1 ms | Low-latency inference |

## 3. Input & Output Contract

- **Input:** 29-feature numerical vector from the frozen feature contract (`X_test.npy`), normalized via `StandardScaler`.
- **Target Leakage Safeguard:** `ClaimStatus`, `ClaimID`, `PatientID`, and `ProviderID` are strictly excluded from input features.
- **Output:** Raw logit passed through `torch.sigmoid()` producing calibrated fraud probability $P(Y=1 \mid X) \in [0.0, 1.0]$. Default classification threshold is $\theta = 0.50$.

## 4. Known Limitations

1. **Non-Tree Over-Smoothing:** Residual blocks maintain high gradient flow, but can over-smooth distinct categorical boundaries compared to decision tree partitions.
2. **Feature Scale Sensitivity:** Requires standard scaling of continuous features; unscaled inputs degrade performance significantly.

**Evidence:** `Approch-2-DL/scripts/submission_models.py`, `Approch-2-DL/models/residualmlp.pt`, `SUBMISSION_VERIFICATION_REPORT.md`
