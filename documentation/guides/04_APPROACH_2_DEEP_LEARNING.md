# Approach 2: Deep Learning Architectures & Tabular Neural Modeling

## 1. Architectural Philosophy and Lead Authorship

Approach 2 investigates the efficacy of deep neural representations for imbalanced clinical insurance fraud detection.
- **Lead Developer:** M. Jagadeshwar (Roll No. 23BDS033)
- **Collaborators:** J. Ganesh (23BDS024), B. Varshith (23BDS011)
- **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)
- **Institution:** Indian Institute of Information Technology (IIIT) Dharwad
- **Directory Root:** `Approch-2-DL/`

Historically, tabular data has been dominated by tree ensembles. Approach 2 explores whether modern neural architectures—specifically deep residual topologies, 1D convolutions, self-attention mechanisms, and reconstruction autoencoders—can match or exceed classical benchmarks on imbalanced medical claims.

```mermaid
flowchart TD
    subgraph Data Pipeline
        Contract["Frozen 29-Feature Preprocessing Contract"] --> DataLoaders["PyTorch DataLoaders (Batch Size=128)"]
    end

    subgraph Supervised Architectures
        DataLoaders --> MLP["1. Baseline MLP<br/>(64 -> 32 -> 1 + ReLU + Dropout 0.2)"]
        DataLoaders --> ResMLP["2. Residual MLP<br/>(2 Residual Blocks + Skip Connections)"]
        DataLoaders --> CNN1D["3. 1D CNN<br/>(Conv1d 1->8->16 Feature Convolutions)"]
        DataLoaders --> TabTrans["4. TabTransformer<br/>(Multi-Head Self-Attention d=32)"]
    end

    subgraph Unsupervised Architecture
        DataLoaders --> AE["5. Reconstruction Autoencoder<br/>(29 -> 32 -> 10 -> 32 -> 29 on Legitimate Claims)"]
    end

    subgraph Optimization Engine
        MLP & ResMLP & CNN1D & TabTrans --> BCE["Weighted BCE Loss<br/>pos_weight = 15.67"]
        AE --> MSE["Mean Squared Reconstruction Error<br/>Threshold = 0.1286"]
        BCE & MSE --> Adam["AdamW (Supervised) / Adam (AE)"]
        Adam --> EarlyStop["Early Stopping on Validation PR-AUC / Val MSE (Patience=15)"]
    end
```

---

## 2. Mathematical Formulations of the 5 Neural Architectures

### 1. Baseline Multilayer Perceptron (`MLP`)
A feedforward neural network with dropout regularization (`p = 0.20`) mapping the 29-dimensional tabular input:
$$\begin{aligned}
h_1 &= \text{Dropout}_{0.2}\left(\text{ReLU}\left(W_1 x + b_1\right)\right), \quad W_1 \in \mathbb{R}^{64 \times 29} \\
h_2 &= \text{Dropout}_{0.2}\left(\text{ReLU}\left(W_2 h_1 + b_2\right)\right), \quad W_2 \in \mathbb{R}^{32 \times 64} \\
z &= W_3 h_2 + b_3, \quad W_3 \in \mathbb{R}^{1 \times 32}
\end{aligned}$$
- **Total Trainable Parameters:** 4,033
- **Best Validation Epoch:** Epoch 34
- **Test PR-AUC:** 95.38% | **Test ROC-AUC:** 99.73% | **Test F1:** 90.70%

### 2. Deep Residual Multilayer Perceptron (`ResidualMLP`)
Inspired by ResNet, this architecture employs identity skip connections across two `ResidualBlock(width=64)` modules:
$$\begin{aligned}
v_0 &= \text{ReLU}\left(W_{\text{in}} x + b_{\text{in}}\right), \quad W_{\text{in}} \in \mathbb{R}^{64 \times 29} \\
v_{l+1} &= \text{ReLU}\left(v_l + \mathcal{F}(v_l; \Theta_l)\right), \quad \text{for } l \in \{0, 1\} \\
\mathcal{F}(v) &= W_{l,2} \left(\text{Dropout}_{0.2}\left(\text{ReLU}\left(W_{l,1} v + b_{l,1}\right)\right)\right) + b_{l,2} \\
z &= W_{\text{out}} v_2 + b_{\text{out}}
\end{aligned}$$
- **Total Trainable Parameters:** 18,625
- **Best Validation Epoch:** Epoch 42
- **Test PR-AUC:** 95.67% | **Test ROC-AUC:** 99.75% | **Test F1:** 86.08% (Accuracy 98.37%, Precision 87.18%, Recall 85.00%)

### 3. One-Dimensional Convolutional Network (`CNN1D`)
Treats the standardized 29-feature tabular vector as a 1D signal (`1 -> 8 -> 16` channels with kernel size 3, padding 1):
$$\begin{aligned}
A^{(1)} &= \text{ReLU}\left(\text{Conv1D}(x; K_1, S=1, P=1)\right), \quad K_1 \in \mathbb{R}^{8 \times 1 \times 3} \\
A^{(2)} &= \text{ReLU}\left(\text{Conv1D}(A^{(1)}; K_2, S=1, P=1)\right), \quad K_2 \in \mathbb{R}^{16 \times 8 \times 3} \\
u &= \text{Dropout}_{0.2}\left(\text{Flatten}\left(A^{(2)}\right)\right) \in \mathbb{R}^{464} \\
h &= \text{ReLU}\left(W_h u + b_h\right), \quad W_h \in \mathbb{R}^{32 \times 464} \\
z &= W_{\text{out}} h + b_{\text{out}}, \quad W_{\text{out}} \in \mathbb{R}^{1 \times 32}
\end{aligned}$$
- **Total Trainable Parameters:** 15,345
- **Best Validation Epoch:** Epoch 41
- **Test PR-AUC:** 98.82% | **Test ROC-AUC:** 99.92% | **Test F1:** 90.91%

### 4. Tabular Transformer (`TabTransformer`)
Projects every standardized input coordinate (`1 -> embed_dim=32`) into a 29-token sequence, processes contextual interactions through 2 Transformer encoder layers (`num_heads=4`, `dim_feedforward=128`, `dropout=0.1`), and classifies via a flattened MLP head (`928 -> 64 -> 1`):
$$\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{Q K^T}{\sqrt{d_k}}\right) V$$
- **Total Trainable Parameters:** 84,993
- **Best Validation Epoch:** Epoch 25
- **Test PR-AUC:** 99.03% | **Test ROC-AUC:** 99.93% | **Test F1:** 90.91% (Accuracy 98.81%, Precision 83.33%, Recall 100.00%)

### 5. Reconstruction Autoencoder Anomaly Detector (`Autoencoder`)
An unsupervised bottleneck architecture ($29 \rightarrow 32 \rightarrow 10 \rightarrow 32 \rightarrow 29$, **2,599 trainable parameters**) trained with Adam MSE loss exclusively on legitimate training claims ($Y = 0$):
$$\begin{aligned}
\text{Encoder: } & z = W_2 \, \text{ReLU}\left(W_1 x + b_1\right) + b_2, \quad z \in \mathbb{R}^{10} \\
\text{Decoder: } & \hat{x} = W_4 \, \text{ReLU}\left(W_3 z + b_3\right) + b_4, \quad \hat{x} \in \mathbb{R}^{29}
\end{aligned}$$
- **Reconstruction Anomaly Metric:**
  $$\text{Loss}_{\text{MSE}}(x, \hat{x}) = \frac{1}{29} \sum_{j=1}^{29} \left(x_j - \hat{x}_j\right)^2$$
- **Fitted Decision Threshold:** $\tau = 0.1286$ (calibrated at the 95th percentile of validation reconstruction errors).
- **Fraud Prediction Rule:** If $\text{Loss}_{\text{MSE}}(x, \hat{x}) > 0.1286 \implies \text{Fraud}$, else $\text{Legitimate}$ (normalized score is not a calibrated probability).

---

## 3. Critical Research Finding: Why the Autoencoder Fails on Insurance Fraud

The empirical evaluation reveals a profound disparity between supervised deep learning models and unsupervised anomaly reconstruction:

| Model Architecture | Test PR-AUC | Test ROC-AUC | Test Precision | Test Recall | Test F1-Score |
|---|---|---|---|---|---|
| **TabTransformer** | **99.03%** | 99.93% | 83.33% | 100.00% | **90.91%** |
| **CNN1D** | **98.82%** | 99.92% | 83.33% | 100.00% | **90.91%** |
| **ResidualMLP** | **95.67%** | 99.75% | 87.18% | 85.00% | **86.08%** |
| **MLP (Baseline)** | **95.38%** | 99.73% | 84.78% | 97.50% | **90.70%** |
| **Autoencoder (Anomaly)**| **5.23%** | 46.02% | 3.70% | 2.50% | **2.99%** |

### Research Analysis & Scientific Explanation
1. **Reconstruction vs. Malicious Intent:** The autoencoder minimizes general Euclidean reconstruction loss. In healthcare claims, high reconstruction error frequently occurs on legitimate, rare medical procedures (e.g., highly specialized pediatric neurosurgery) rather than intentional fraud.
2. **Subtle Fraud Signatures:** Insurance fraud often involves structurally valid claims with subtle financial discrepancies (e.g. routine office visits billed at maximum allowable rates). The autoencoder reconstructs these standard demographic vectors with near-zero error, completely missing the fraud.
3. **Conclusion for Clinical Deployment:** Unsupervised anomaly detection is insufficient as a standalone fraud detector in tabular healthcare insurance. Supervised, cost-sensitive discriminators are non-negotiable.

---

## 4. Training Engine & Class-Weighted Optimization

All supervised PyTorch models are trained under a unified optimization loop in `Approch-2-DL/scripts/dl_common.py`:

### Class-Weighted Binary Cross-Entropy Loss
Because fraudulent cases represent only $6.0\%$ of the cohort, standard BCE loss causes gradient collapse toward the majority class. The loss function applies an inverse-prevalence positive weight:
$$w_{\text{pos}} = \frac{N_{\text{legitimate}}}{N_{\text{fraud}}} \approx \frac{4230}{270} \approx 15.67$$

$$\mathcal{L}_{\text{BCE}}(z, y) = -\frac{1}{N} \sum_{i=1}^N \left[ w_{\text{pos}} \cdot y_i \log \sigma(z_i) + (1 - y_i) \log(1 - \sigma(z_i)) \right]$$

### Optimization Configuration
- **Optimizer:** AdamW with initial learning rate $\eta = 10^{-3}$ and weight decay $\lambda = 10^{-4}$.
- **Batch Size:** 128 samples per batch.
- **LR Scheduler:** `torch.optim.lr_scheduler.ReduceLROnPlateau(mode='max', factor=0.5, patience=5)`, monitoring validation PR-AUC.
- **Early Stopping:** Training terminates if validation PR-AUC does not improve for 15 consecutive epochs. The best model checkpoint is automatically reloaded.

---

## 5. Comprehensive Directory & File Inventory for Approach 2

### Scripts (`Approch-2-DL/scripts/`)
- `dl_common.py`: Core PyTorch dataset definitions (`FraudDataset`), contract loaders, baseline `MLP` class definition, and evaluation metrics calculations (PR-AUC, ROC-AUC, F1, Precision, Recall, Accuracy).
- `submission_models.py`: Definitions for `ResidualMLP` (`18,625` params) and `CNN1D` (`15,345` params) neural architectures.
- `dl_advanced_models.py`: Implementations of `TabTransformer` (`84,993` params) with multi-head attention and `Autoencoder` (`2,599` params) anomaly detector.
- `train_mlp.py`: Dedicated training pipeline for the baseline `MLP` model (`4,033` params) on the frozen 29-feature contract.
- `train_advanced.py`: Training script for `TabTransformer` and `Autoencoder` (`--model TabTransformer|Autoencoder`).
- `train_supervised.py`: Training script for `ResidualMLP` and `CNN1D` (`--model ResidualMLP|CNN1D`).
- `evaluate_mlp.py`: Generates comprehensive diagnostic evaluation artifacts: confusion matrices, ROC curves, PR curves, and loss progression plots.

### Model Artifacts (`Approch-2-DL/models/`)
- `mlp/mlp_best.pt`: Serialized PyTorch state dictionary for the baseline MLP.
- `residualmlp/residualmlp_best.pt`: Checkpoint for ResidualMLP.
- `cnn1d/cnn1d_best.pt`: Checkpoint for CNN1D.
- `tabtransformer/tabtransformer_best.pt`: Checkpoint for TabTransformer.
- `autoencoder/autoencoder_best.pt`: Checkpoint for the Autoencoder anomaly detector.

### Evaluation Results & Contracts (`Approch-2-DL/results/`)
- `mlp_metrics.json` & `mlp_metrics.csv`: Validation and test set performance metrics for MLP.
- `residualmlp_metrics.json`: Performance metrics for ResidualMLP.
- `cnn1d_metrics.json`: Performance metrics for CNN1D.
- `tabtransformer_metrics.json`: Performance metrics for TabTransformer.
- `autoencoder_metrics.json`: Performance metrics and reconstruction error distributions for Autoencoder.
- `inference_smoke_test.json`: Smoke test verification payload for deep learning inference.
- `processed/contract_metadata.json`: Metadata capturing tensor shapes, feature contracts, and normalization parameters.
- `processed/feature_names.txt`: Text file listing the 29 ordered feature names.

> [!NOTE]
> **Runtime Threading & Autoencoder Scoring Clarifications (`2026-11-11`):**
> - [`set_seed()`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_common.py#L29-L38) invokes `torch.set_num_threads(2)` so small tabular CPU batches leave the demo server responsive instead of saturating every core.
> - [`Autoencoder.predict_logit()`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/scripts/dl_advanced_models.py#L107-L117) documents that it is an optional scoring utility rather than the training loss: the canonical trainer minimizes MSE exclusively on legitimate training claims before fitting the validation anomaly threshold (`fit_threshold()`), so mapping `threshold` to zero yields a decision margin rather than a learned or calibrated fraud probability.

**Evidence:** `Approch-2-DL/scripts/dl_common.py`, `Approch-2-DL/scripts/dl_advanced_models.py`, `Approch-2-DL/scripts/submission_models.py`, `Approch-2-DL/results/tabtransformer_metrics.json`, `Approch-2-DL/results/processed/feature_names.txt`.
