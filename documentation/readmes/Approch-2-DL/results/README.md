# Approach 2 Evaluation Results (`Approch-2-DL/results/`)

## 1. Directory Overview

This directory stores the official empirical benchmark metrics, validation histories, and contract metadata for all five deep learning architectures.

---

## 2. Benchmark Artifacts & Metrics Files

- [`mlp_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/mlp_metrics.json) & [`mlp_metrics.csv`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/mlp_metrics.csv):
  - Accuracy: 98.81% | Precision: 84.78% | Recall: 97.50% | F1: 90.70% | ROC-AUC: 99.73% | PR-AUC: 95.38%.
- [`residualmlp_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/residualmlp_metrics.json):
  - Accuracy: 98.37% | Precision: 87.18% | Recall: 85.00% | F1: 86.08% | ROC-AUC: 99.75% | PR-AUC: 95.67%.
- [`cnn1d_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/cnn1d_metrics.json):
  - Accuracy: 98.81% | Precision: 83.33% | Recall: 100.00% | F1: 90.91% | ROC-AUC: 99.92% | PR-AUC: 98.82%.
- [`tabtransformer_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/tabtransformer_metrics.json):
  - Accuracy: 98.81% | Precision: 83.33% | Recall: 100.00% | F1: 90.91% | ROC-AUC: 99.93% | PR-AUC: **99.03%**.
- [`autoencoder_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/autoencoder_metrics.json):
  - Accuracy: 90.37% | Precision: 3.70% | Recall: 2.50% | F1: 2.99% | ROC-AUC: 46.02% | PR-AUC: 5.23%.
  - Reconstruction error threshold: $\tau = 0.1286$ (95th percentile).
- [`inference_smoke_test.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results/inference_smoke_test.json): Smoke test verification payload.
- `processed/contract_metadata.json`: Feature vector dimensions, tensor shapes, and preprocessor paths.
- `processed/feature_names.txt`: Text file listing the 29 ordered feature names.
