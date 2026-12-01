# Approach 2 Deep Learning Evaluation Visualizations (`Approch-2-DL/evaluation/`)

## 1. Directory Overview

This directory stores diagnostic evaluation charts and training progression curves for the deep learning models.

---

## 2. Graphical Artifacts

- `mlp_confusion_matrix.png`: Test set confusion matrix for the baseline MLP at decision threshold 0.50 (TN=628, FP=7, FN=1, TP=39).
- `mlp_roc_curve.png`: Receiver Operating Characteristic curve (ROC-AUC = 99.73%).
- `mlp_pr_curve.png`: Precision-Recall curve illustrating Average Precision (PR-AUC = 95.38%).
- `mlp_training_history.png`: Epoch-by-epoch loss reduction and validation PR-AUC convergence curves showing optimal checkpoint selection at Epoch 34.

> [!NOTE]
> **Full 5-Model Metrics Location (Verified 2026-11-11):** While the visual PNG charts above render plots for the baseline `MLP` checkpoint, complete per-model metrics and confusion matrices for all five Approach 2 architectures (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`) are stored in [`../results/README.md`](../results/README.md) (`*_metrics.json`) and summarized in [`../documentation/README.md`](../documentation/README.md).
