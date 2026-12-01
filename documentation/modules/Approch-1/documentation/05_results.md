# Empirical Results & Four-Paradigm Comparative Benchmark

[Documentation index](../../../../Approch-1/documentation/README.md)

Sources: `evaluation/model_results.json`, `evaluation/benchmark_comparison.json`, `evaluation/cross_validation_results.json`, and `Approch-2-DL/results/*.json`.

---

## 1. Held-Out Test Set Comparison ($N=675$, 40 Fraud, 635 Legitimate)

The 4,500 empirical claims are partitioned using stratified random sampling into 70% train ($N=3,150$), 15% validation ($N=675$), and 15% held-out test ($N=675$).

| Model Architecture | Technical Paradigm | Test Accuracy | Test Precision | Test Recall | Test $F_1$ Score | ROC-AUC | PR-AUC | P99 Latency |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **XGBoost** | Paradigm 1: Classical ML | **99.85%** | 97.56% | **100.00%** | **98.77%** | **1.0000** | **1.0000** | 0.0066 ms |
| **HistGradientBoosting** | Paradigm 1: Classical ML | **99.85%** | 97.56% | **100.00%** | **98.77%** | 0.9992 | 0.9744 | 0.0099 ms |
| **Random Forest** | Paradigm 1: Classical ML | **99.85%** | **100.00%** | 97.50% | 0.9873 | **1.0000** | **0.9994** | 0.2657 ms |
| **SVM (RBF Kernel)** | Paradigm 1: Classical ML | 98.96% | 92.31% | 90.00% | 0.9114 | 0.9955 | 0.9252 | 0.0784 ms |
| **DenseMLP (sklearn)** | Paradigm 1/DL (Tabular) | 98.67% | 86.05% | 92.50% | 0.8916 | 0.9959 | 0.9517 | 0.0032 ms |
| **CNN1D (PyTorch)** | Paradigm 2: Tabular DL | 98.81% | 83.33% | **100.00%** | **90.91%** | 0.9992 | 0.9882 | 0.0044 ms |
| **TabTransformer (PyTorch)** | Paradigm 2: Tabular DL | 98.81% | 83.33% | **100.00%** | **90.91%** | **0.9993** | **0.9903** | 0.1417 ms |
| **MLP (PyTorch Baseline)** | Paradigm 2: Tabular DL | 98.81% | 84.78% | 97.50% | 90.70% | 0.9973 | 0.9538 | 0.0009 ms |
| **ResidualMLP (PyTorch)** | Paradigm 2: Tabular DL | 98.37% | 87.18% | 85.00% | 86.08% | 0.9975 | 0.9567 | 0.0013 ms |
| **Logistic Regression** | Paradigm 1: Classical ML | 96.44% | 62.50% | **100.00%** | 0.7692 | 0.9950 | 0.9186 | **0.0008 ms** |
| **Autoencoder (PyTorch)** | Paradigm 2: Tabular DL | 90.37% | 3.70% | 2.50% | 2.99% | 0.4602 | 0.0523 | 0.0016 ms |
| **Agent K Orchestrator** | Paradigm 3: Agentic AI | **99.70%** | 95.24% | **100.00%** | 0.9756 | **1.0000** | **1.0000** | 97.56 ms mean |
| **DecisionRules (Local)** | Paradigm 4: Local Heuristic | 78.52% | 21.62% | **100.00%** | 0.3556 | — | — | Rule triage |

> [!NOTE]
> **Latency Column Clarification:** Classical ML timings above reflect **batch-amortized** per-claim CPU latencies (`Batch_Amortized_Latency_ms` in `evaluation/latency_profile.json`; warmed single-claim P95 latencies are `0.4547 ms` LR, `0.5739 ms` DenseMLP, `0.8187 ms` SVM, `2.7356 ms` XGBoost, `4.8747 ms` GradientBoosting, `139.3140 ms` RandomForest). Paradigm 2 timings show `Test_inference_ms_per_sample` from `benchmark_comparison.json`. Paradigm 3 `AgentK` (`heldout_675` in `cross_paradigm_validation.json`) runs the deterministic 7-tool graph (`TN=633, FP=2, FN=0, TP=40`, `mean=97.56 ms`, `p95=181.94 ms`).

---

## 2. 5-Fold Stratified Cross-Validation Benchmarks (Training Partition)

| Classifier | CV $F_1$ Score (Mean $\pm$ Std) | CV $PR\text{-}AUC$ (Mean $\pm$ Std) | CV $ROC\text{-}AUC$ (Mean $\pm$ Std) |
|---|:---:|:---:|:---:|
| **HistGradientBoosting** | $\mathbf{0.9947 \pm 0.0072}$ | $0.9959 \pm 0.0091$ | $0.9994 \pm 0.0013$ |
| **Random Forest** | $\mathbf{0.9947 \pm 0.0073}$ | $\mathbf{0.9982 \pm 0.0041}$ | $\mathbf{0.9998 \pm 0.0004}$ |
| **XGBoost** | $0.9892 \pm 0.0148$ | $0.9958 \pm 0.0094$ | $0.9987 \pm 0.0030$ |
| **SVM (RBF Kernel)** | $0.8947 \pm 0.0285$ | $0.9535 \pm 0.0166$ | $0.9969 \pm 0.0007$ |
| **DenseMLP (sklearn)** | $0.8839 \pm 0.0271$ | $0.9603 \pm 0.0188$ | $0.9973 \pm 0.0012$ |
| **Logistic Regression** | $0.7932 \pm 0.0285$ | $0.9499 \pm 0.0150$ | $0.9964 \pm 0.0011$ |

---

## 3. Realistic Intake & Chronological Regimes (28 Features, Excluding Cluster)

Measured directly on the 675-claim held-out test set in `submission/results/metrics.csv` (`policy='validation_f1'`):

| Model Architecture | Model Family | Intake Acc (28-Feat) | Intake $F_1$ | Intake $PR\text{-}AUC$ | Temporal $F_1$ (Chrono) |
|---|---|:---:|:---:|:---:|:---:|
| **XGBoost** | Classical Tree Ensemble | **99.85%** | **0.9877** | **1.0000** | **1.0000** |
| **Random Forest** | Classical Bagging Ensemble | **99.85%** | 0.9873 | **1.0000** | **1.0000** |
| **GradientBoosting** | Classical Boosting | **99.85%** | 0.9873 | 0.9765 | **1.0000** |
| **1D-CNN (PyTorch)** | Deep Neural Network | 98.67% | 0.8767 | 0.9667 | 0.8108 |
| **ResidualMLP (PyTorch)** | Deep Neural Network | 97.78% | 0.8315 | 0.8765 | 0.7229 |
| **DenseMLP (PyTorch)** | Deep Neural Network | 97.63% | 0.8222 | 0.8866 | 0.6957 |
| **SVM (RBF Kernel)** | Kernel Classifier | 97.19% | 0.7711 | 0.8181 | 0.7619 (`PR-AUC 0.8396`) |
| **Logistic Regression** | Linear Classifier | 96.00% | 0.7327 | 0.8525 | 0.7397 (`PR-AUC 0.8799`) |

**Core Finding:** When `Cluster` is omitted at intake (28-feature contract), boosted and bagged tree ensembles retain top precision and recall (`XGBoost` $F_1 = 0.9877$, $PR\text{-}AUC = 1.0000$; Temporal $F_1 = 1.0000$), whereas neural networks show pronounced degradation under both unclustered intake (`CNN1D` $F_1 = 0.8767$, `MLP` $0.8222$) and chronological distribution shift (`CNN1D` $0.8108$, `MLP` $0.6957$).

---

## 4. Special Investigations Unit (SIU) 100 Benchmark Adjudication Results

Evaluated on 100 core ground-truth benchmark claims (50 Legitimate, 50 Fraudulent; `evaluation/seed_verification.json`) paired with 100 synthetic hospital statement PDFs in `database/benchmark_bills/` (and 50 supplementary cohort bills in `benchmark_bills/extra_cohort/`):
- **APPROVED:** 36 claims.
- **FLAGGED FOR INVESTIGATION:** 14 claims.
- **ESCALATED TO SIU:** 50 claims.
- **Independent Operational Baseline Note:** No operational false-alert reduction or dollar-savings fraction is claimed here, because the local dataset lacks an external human adjudicator baseline.

---

## 5. Validation & Stress-Test Suite Summary (`evaluation/`)

- **`cross_paradigm_validation.json`:** Passed 10/10 invalid-input rejections and 9/9 boundary checks on Python `3.15.0`; verified `AgentK` (`heldout_675` F1 `0.9756`) and `DecisionRules` (`heldout_675` F1 `0.3556`, `balanced_100` F1 `0.8772`, noting 69 train / 20 val overlap in `balanced_100`).
- **`live_system_validation.json` & `webapp_validation.json`:** Passed `31/31` live server checks (`:8001` + optional legacy stack) and `44/44` in-process `TestClient` checks.
- **`auth_chat_validation.json` & `auth_chat_integration.json`:** Passed `13/13` isolated auth/chat fixture tests and live `/api/chat` integration (`cloud_requests: 0`, `572.21 ms`).
- **`decision_provider_validation.json`:** Passed `21/21` mocked offline failover tests plus `1` live OpenRouter structured-JSON check (`FLAGGED_FOR_INVESTIGATION`, `9.65 s`).
- **`notebook_execution.json` & `concurrency_stress_test_results.json`:** Executed `7/7` canonical notebooks (`01`–`07`, `66.59 s`) and `20/20` concurrent `/api/evaluate` requests (concurrency `10`, `1.11` RPS, `sqlite_wal_integrity: true`).

---

## 6. Visual Artifact Index

- **Multi-Model ROC Curves:** `evaluation/multi_model_roc.png`
- **Multi-Model PR Curves:** `evaluation/multi_model_pr.png`
- **Reliability Calibration Diagram:** `evaluation/calibration_curves.png`
- **Inference Latency vs Performance:** `evaluation/latency_vs_performance.png`
- **Diagnostic Error Audit (FP vs FN):** `evaluation/error_analysis_fp_fn.png`
- **Four-Paradigm Radar Comparison:** `evaluation/four_paradigm_radar_comparison.png`
- **Income vs Claim Amount Scatter:** `evaluation/income_vs_claim_amount_scatter.png`
- **Cluster Fraud Prevalence:** `evaluation/cluster_fraud_distribution.png`
- **Correlation Heatmap:** `evaluation/correlation_matrix_heatmap.png`
- **Specialty vs Claim Type Heatmap:** `evaluation/specialty_vs_claim_type_fraud_heatmap.png`

---

## 7. Legacy 5-Model Baseline Snapshot (September 2026, Preserved Intact)

> **Superseded / Extended (verified 2026-11-11):** The original 5-classifier snapshot below (`2026-09-13`) is preserved verbatim; current November 2026 benchmarks add `DenseMLP`, Approach 2 deep architectures, `Agent K`, `DecisionRules`, 4-regime evaluation, and live validation reports in Sections 1–6 above.

# Saved results and error analysis

Sources: [model_results.csv](../../../../Approch-1/evaluation/model_results.csv), [model_results.json](../../../../Approch-1/evaluation/model_results.json), [training_metrics.json](../../../../Approch-1/logs/training_metrics.json), and [result_analysis.txt](../../../../Approch-1/evaluation/result_analysis.txt). Tables below round the saved values to four decimals. They are a documentation snapshot, not an automatically refreshed dashboard.

## Validation comparison

Validation contains 675 claims: 41 Fraud and 634 Legitimate.

| Model | Accuracy | Precision | Recall | F1 | ROC AUC | Average precision |
|---|---:|---:|---:|---:|---:|---:|
| LogisticRegression | 0.9778 | 0.7407 | 0.9756 | 0.8421 | 0.9945 | 0.9411 |
| RandomForest | 0.9985 | 1.0000 | 0.9756 | 0.9877 | 1.0000 | 1.0000 |
| XGBoost | 0.9985 | 1.0000 | 0.9756 | 0.9877 | 1.0000 | 0.9994 |
| SVM | 0.9837 | 0.8000 | 0.9756 | 0.8791 | 0.9941 | 0.9442 |
| **GradientBoosting** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **1.0000** |

**Selected model: GradientBoosting**, matching [best_model.txt](../../../../Approch-1/evaluation/best_model.txt). Selection uses validation F1.

## Held-out test comparison

Test contains 675 claims: 40 Fraud and 635 Legitimate.

| Model | Accuracy | Precision | Recall | F1 | ROC AUC | Average precision |
|---|---:|---:|---:|---:|---:|---:|
| LogisticRegression | 0.9644 | 0.6250 | 1.0000 | 0.7692 | 0.9950 | 0.9186 |
| RandomForest | 0.9985 | 1.0000 | 0.9750 | 0.9873 | 1.0000 | 0.9994 |
| XGBoost | 0.9985 | 0.9756 | 1.0000 | 0.9877 | 1.0000 | 1.0000 |
| SVM | 0.9778 | 0.7451 | 0.9500 | 0.8352 | 0.9955 | 0.9252 |
| GradientBoosting | 0.9985 | 1.0000 | 0.9750 | 0.9873 | 0.9847 | 0.9765 |

XGBoost has the highest saved test F1, but this does not replace the validation-selected model. RandomForest test ROC AUC rounds to 1.0000; the stored value is approximately 0.99996063.

## Confusion counts

| Model | TN | FP | FN | TP | Total |
|---|---:|---:|---:|---:|---:|
| LogisticRegression | 611 | 24 | 0 | 40 | 675 |
| RandomForest | 635 | 0 | 1 | 39 | 675 |
| XGBoost | 634 | 1 | 0 | 40 | 675 |
| SVM | 622 | 13 | 2 | 38 | 675 |
| GradientBoosting | 635 | 0 | 1 | 39 | 675 |

LogisticRegression detected all labeled fraud in this test block while flagging 24 legitimate claims. XGBoost detected all 40 with one false alarm. RandomForest and GradientBoosting each missed one fraud and raised no false alarms. These are observations on this split, not guarantees about future claims or insurance payment decisions.

With only 40 positive test cases, one additional missed fraud changes recall by 2.5 percentage points. The small differences among the strongest models do not establish a reliable operational ranking.

## Saved run metadata

The log records Python 3.11.2, scikit-learn 1.9.1, 29 features, seed 42, and generation time `2026-09-13 04:44:42` (timezone unspecified). It does not record a complete dependency lockfile.

| Model | Fit seconds | Predict 100 rows, seconds | Saved bytes |
|---|---:|---:|---:|
| LogisticRegression | 0.013 | 0.0003 | 1,103 |
| RandomForest | 0.625 | 0.0537 | 3,465,961 |
| XGBoost | 0.028 | 0.0006 | 85,788 |
| SVM | 0.285 | 0.0025 | 96,459 |
| GradientBoosting | 0.192 | 0.0013 | 723,352 |

These are recorded timings from one run, not a controlled serving benchmark. The log's `test_metrics` object contains both `Val_*` and `Test_*` fields. Its `positive_class_weight` label says `balanced` for every model; consult the training source for XGBoost's actual `scale_pos_weight` setting.

## Evaluation figures

![Validation and test F1](../../../../Approch-1/evaluation/model_comparison_f1.png)

![False positives and false negatives](../../../../Approch-1/evaluation/error_analysis_fp_fn.png)

Per-model confusion matrices, ROC curves, and PR curves are in `evaluation/` with prefixes `cm_`, `roc_`, and `pr_`. Global feature-importance figures exist for [RandomForest](../../../../Approch-1/evaluation/feature_importance_RandomForest.png) and [XGBoost](../../../../Approch-1/evaluation/feature_importance_XGBoost.png). Their importance definitions differ by estimator; neither provides a causal or claim-specific explanation.
