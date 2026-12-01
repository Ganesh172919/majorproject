# Approach 2 Trained Checkpoints (`Approch-2-DL/models/`)

## 1. Directory Overview

This directory contains the serialized PyTorch state dictionary checkpoints for all five trained deep learning models.

---

## 2. Model Checkpoint Inventory

| Model Subfolder | Checkpoint File | Architecture | Parameters | Best Epoch | Test PR-AUC |
|---|---|---|---|---|---|
| `mlp/` | `mlp_best.pt` | Feedforward `MLP` ($29 \rightarrow 64 \rightarrow 32 \rightarrow 1$) | 4,033 | 34 | 95.38% |
| `residualmlp/` | `residualmlp_best.pt` | `ResidualMLP` with 2 identity skip blocks | 18,625 | 42 | 95.67% |
| `cnn1d/` | `cnn1d_best.pt` | `CNN1D` 1D Convolutional Network ($1 \rightarrow 8 \rightarrow 16$) | 15,345 | 41 | 98.82% |
| `tabtransformer/` | `tabtransformer_best.pt` | `TabTransformer` Multi-Head Self-Attention ($d=32$, 4 heads, 2 layers) | 84,993 | 25 | **99.03%** |
| `autoencoder/` | `autoencoder_best.pt` | Unsupervised Bottleneck `Autoencoder` ($29 \rightarrow 32 \rightarrow 10 \rightarrow 32 \rightarrow 29$) | 2,599 | Early Stop (MSE) | 5.23% |
