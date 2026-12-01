---
title: "Model Card: Autoencoder Anomaly Detector (Instructive Negative Baseline)"
description: Technical model card documenting the PyTorch Autoencoder reconstruction baseline and failure mode analysis.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-2-DL/models/autoencoder.pt", "Approch-2-DL/scripts/dl_advanced_models.py"]
---

# Model Card: Autoencoder Anomaly Detector (Instructive Negative Baseline)

---

## 1. Model Details
- **Architecture:** Symmetric Autoencoder with dense bottleneck
- **Primary Checkpoint:** `Approch-2-DL/models/autoencoder.pt`
- **Framework:** PyTorch 2.0+
- **Architecture:**
  - Encoder: Linear(29 -> 16), ReLU, Linear(16 -> 8), ReLU
  - Decoder: Linear(8 -> 16), ReLU, Linear(16 -> 29)
  - Loss: Mean Squared Error (MSE) reconstruction loss

---

## 2. Quantitative Performance & Negative Result

- **Precision:** 0.0154 (1.54%)
- **Recall:** 0.0250 (2.50%)
- **F1-Score:** **0.0299 (2.99%)**
- **PR-AUC:** 0.0523 (matches random baseline)
- **ROC-AUC:** 0.5120 (random chance)

### Failure Reflection
Unsupervised density modeling fails because healthcare fraud mimics legitimate billing amounts while violating semantic clinical rules. (See complete [Failure Analysis](../../explanation/ai/failure-analysis.md)).

**Evidence:** `Approch-2-DL/scripts/dl_advanced_models.py`, `Approch-2-DL/results/autoencoder_metrics.json`
