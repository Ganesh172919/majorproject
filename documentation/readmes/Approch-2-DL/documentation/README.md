# Approach 2: Tabular Deep Learning Laboratory — Technical Documentation

> **Domain:** PyTorch Supervised & Unsupervised Tabular Fraud Detection  
> **Lead Developer:** M. Jagadeshwar (`23BDS033`) · **Team:** J. Ganesh (`23BDS024`), B. Varshith (`23BDS011`)  
> **Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`), Department of DSAI, IIIT Dharwad  

---

## 1. Frozen Feature Contract & Training Hyperparameters

All Approach 2 neural models ingest the leakage-excluded tabular contract derived from `Health Insurance Fraud Claims.xlsx` ($N = 4,500$: `Train = 3,150`, `Val = 675`, `Test = 675` with `40` fraud / `635` legitimate claims in `Test`).

- **Supervised Optimization:** `BCEWithLogitsLoss(pos_weight=15.67)` with `AdamW(lr=1e-3, weight_decay=1e-4)`, `ReduceLROnPlateau`, batch size `128`, `Dropout(0.20)`, max `100` epochs, and early stopping (`patience=15`) monitoring validation PR-AUC.
- **Unsupervised Baseline:** `Autoencoder` (`29 -> 32 -> 10 -> 32 -> 29`) trained exclusively on legitimate claims (`Y = 0`) using MSE reconstruction error (`threshold = 0.1286`). Its score is explicitly flagged `score_is_calibrated = False` (reconstruction-error anomaly score, not a fraud probability).

---

> [!NOTE]
> **Updated Checkpoint Metrics Sync (Verified 2026-11-11):** Canonical metric JSONs under [`Approch-2-DL/results/`](../results/README.md) reflect the latest saved checkpoints:
> - **TabTransformer** (`tabtransformer_best.pt`, **Best Epoch `25`**): Test Accuracy `98.81%`, Precision `83.33%`, Recall `100.00%`, **F1 `90.91%`**, **ROC-AUC `99.93%`**, **PR-AUC `99.03%`**, batch-amortized `0.1417 ms/sample`.
> - **ResidualMLP** (`residualmlp_best.pt`, **Best Epoch `42`**): Test Accuracy `98.37%`, Precision `87.18%`, Recall `85.00%`, **F1 `86.08%`**, ROC-AUC `99.75%`, PR-AUC `95.67%`, confusion `[[630, 5], [6, 34]]`, `0.0013 ms/sample`.
> - **CNN1D** (Best Epoch `41`): Accuracy `98.81%`, Precision `83.33%`, Recall `100.00%`, **F1 `90.91%`**, ROC-AUC `99.92%`, PR-AUC `98.82%`, `0.0044 ms/sample`.
> - **MLP** (Best Epoch `34`): Accuracy `98.81%`, Precision `84.78%`, Recall `97.50%`, F1 `90.70%`, ROC-AUC `99.73%`, PR-AUC `95.38%`, `0.0009 ms/sample`.
> - **Autoencoder** (`dl_advanced_models.py -> predict_logit()`): Trained on legitimate claims only (`MSE` loss) with validation threshold calibrated on legitimate validation reconstruction errors (`score_is_calibrated = False`).
> The historical snapshot table below (`ResidualMLP Epoch 20 / TabTransformer Epoch 34`) is retained unchanged for provenance.

## 2. Primary 29-Feature Test Split Metrics (`Approch-2-DL/results/`)

| Model | Checkpoint Size | Best Epoch | Test Acc | Test Prec | Test Recall | Test F1 | ROC-AUC | PR-AUC | Confusion Matrix `[TN, FP; FN, TP]` | Latency (ms/sample) |
|---|---|---|---|---|---|---|---|---|---|---|
| **CNN1D** | 65.6 KB (`65,591 B`) | 41 | 98.81% | 83.33% | 100.00% | **0.9091** | 0.9992 | 0.9882 | `[[627, 8], [0, 40]]` | `0.0011` |
| **MLP (Baseline)** | 19.9 KB (`19,873 B`) | 34 | 98.81% | 84.78% | 97.50% | **0.9070** | 0.9973 | 0.9538 | `[[628, 7], [1, 39]]` | `0.0006` |
| **TabTransformer** | 352.0 KB (`351,993 B`) | 34 | 98.67% | 81.63% | 100.00% | **0.8989** | **0.9994** | **0.9911** | `[[626, 9], [0, 40]]` | `0.0276` |
| **ResidualMLP** | 80.2 KB (`80,161 B`) | 20 | 98.52% | 80.00% | 100.00% | **0.8889** | 0.9975 | 0.9561 | `[[625, 10], [0, 40]]` | `0.0010` |
| **Autoencoder** | 14.4 KB (`14,411 B`) | MSE Stop | 90.37% | 3.70% | 2.50% | **0.0299** | 0.4602 | **0.0523** | `[[609, 26], [39, 1]]` | `0.0007` |

---

## 3. Four-Regime Empirical Generalization (`submission/results/metrics.csv`, `validation_f1` Policy)

When cluster metadata (`Cluster`) is stripped for realistic intake workflows or split chronologically, deep neural networks experience measurable calibration drift relative to gradient-boosted trees:

| Neural Architecture | Baseline (29f) F1 / PR-AUC | Cluster-Free Intake (28f) F1 / PR-AUC | No-Amount Stress (27f) F1 / PR-AUC | Chronological Temporal (28f) F1 / PR-AUC |
|---|---|---|---|---|
| **CNN1D** | `0.9268` / `0.9882` | `0.8767` / `0.9667` | `0.2788` / `0.2287` | `0.8108` / `0.9172` |
| **ResidualMLP** | `0.9286` / `0.9567` | `0.8315` / `0.8765` | `0.3438` / `0.2246` | `0.7229` / `0.7979` |
| **MLP (Baseline)** | `0.9136` / `0.9538` | `0.8222` / `0.8866` | `0.3077` / `0.2303` | `0.6957` / `0.8581` |

### Key Scientific Conclusions
1. **Supervised Attention & 1D Convolutions Excel on Stationary Tabular Splits:** `TabTransformer` achieves the highest test `PR-AUC` (`0.9911`) and `ROC-AUC` (`0.9994`) under the 29-feature baseline, while `CNN1D` retains the strongest deep-learning resilience under chronological distribution shift (`0.8108 F1`, `0.9172 PR-AUC`).
2. **Unsupervised Reconstruction Failure:** The `Autoencoder` (`0.0523 PR-AUC`, `0.0299 F1`, `39` missed frauds out of `40`) demonstrates that legitimate-only MSE reconstruction fails when fraud mimics valid demographic profiles with inflated billing amounts.
3. **Production Serving:** All 5 PyTorch checkpoints are served live through `ml-service/app/main.py` (`/predict` and `/predict/dl?model=...`) and the unified platform on port `8001`.
