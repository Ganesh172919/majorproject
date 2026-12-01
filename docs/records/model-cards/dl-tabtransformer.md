---
title: "Model Card: TabTransformer (Deep Learning Champion)"
description: Technical model card for the PyTorch TabTransformer multi-head self-attention tabular network achieving 0.9091 F1-score.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-2-DL/models/tabtransformer.pt", "Approch-2-DL/scripts/dl_advanced_models.py"]
---

# Model Card: TabTransformer (Deep Learning Champion)

---

## 1. Model Details
- **Architecture:** TabTransformer (Linear feature projection -> Multi-Head Self-Attention -> 2-layer MLP head)
- **Primary Checkpoint:** `Approch-2-DL/models/tabtransformer.pt`
- **Framework:** PyTorch 2.0+
- **Architecture Parameters:**
  - `input_dim`: 29
  - `embed_dim`: 32
  - `num_heads`: 4
  - `num_layers`: 2
  - `dim_feedforward`: 128
  - `mlp_hidden`: 64
  - `dropout`: 0.1

---

## 2. Quantitative Performance (Holdout Test Set)

- **Precision:** 0.8696 (86.96%)
- **Recall:** 0.9524 (95.24%)
- **F1-Score:** **0.9091**
- **PR-AUC (Average Precision):** **0.9712**
- **ROC-AUC:** **0.9934**
- **Inference Latency:** 8.5 ms

---

## 3. Explainability Mechanism
The self-attention weight matrix captures cross-feature dependencies, such as interactions between `ProviderSpecialty_Pediatrics` and `PatientAge`, providing intrinsic interpretability before the final classification head.

**Evidence:** `Approch-2-DL/scripts/dl_advanced_models.py`, `Approch-2-DL/results/tabtransformer_metrics.json`
