# Approach 1 Evaluation Benchmarks & Visualizations (`Approch-1/evaluation/`)

## 1. Directory Overview

This directory stores the official evaluation artifacts, confusion matrices, ROC/PR curves, and exploratory data analysis plots emitted by the Approach 1 classical machine learning pipeline.

---

## 2. Benchmark Artifacts & Metrics Files

- [`model_results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/model_results.json) & [`model_results.csv`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/model_results.csv):
  - Latest 6-model held-out test results (`model_results.json`, 675 samples: 40 fraud, 635 legitimate):
    - `RandomForest`: Accuracy 99.85%, Precision 100.00%, Recall 97.50%, F1 98.73%, ROC-AUC 99.996%, PR-AUC 99.94%.
    - `XGBoost`: Accuracy 99.85%, Precision 97.56%, Recall 100.00%, F1 98.77%, ROC-AUC 100.00%, PR-AUC 100.00%.
    - `GradientBoosting`: Accuracy 99.85%, Precision 97.56%, Recall 100.00%, F1 98.77%, ROC-AUC 99.92%, PR-AUC 97.44%.
    - `SVM`: Accuracy 98.96%, Precision 92.31%, Recall 90.00%, F1 91.14%, ROC-AUC 99.55%, PR-AUC 92.52%.
    - `LogisticRegression`: Accuracy 96.44%, Precision 62.50%, Recall 100.00%, F1 76.92%, ROC-AUC 99.50%, PR-AUC 91.86%.
    - `DenseMLP`: Accuracy 98.67%, Precision 86.05%, Recall 92.50%, F1 89.16%, ROC-AUC 99.59%, PR-AUC 95.17%.
  - *(Historical October 2026 5-model CSV baseline: `GradientBoosting` Acc 99.85%, Prec 100%, Rec 97.5%, F1 98.73%, ROC-AUC 98.47%, PR-AUC 97.65%; `SVM` Acc 97.78%, Prec 74.51%, Rec 95.0%, F1 83.52%, PR-AUC 92.52%.)*
- [`best_model.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/best_model.txt): Records the validation-selected optimal model (`GradientBoosting` based on validation F1).
- [`cross_validation_results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/cross_validation_results.json): 5-fold stratified cross-validation performance scores across all 6 models.
- [Concurrency report](concurrency_stress_test_results.json) records 20 of 20 synthetic requests at six concurrent workers. Median latency was 2.45 s and p95 was 3.90 s. The isolated SQLite ledger contained 20 claims, 220 model records and 20 decision audits and passed `quick_check`.
- [`benchmark_comparison.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/benchmark_comparison.json): Comparative analysis across Approach 1 & Approach 2 algorithms.
- [`indian_agentic_benchmark.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/indian_agentic_benchmark.json): 50-case Indian Clinical Real-Data Agentic AI Cohort telemetry (`25` Legitimate, `25` Fraud; Approach 3 confusion counts `TP=25, FP=0, TN=25, FN=0`, `f1_score=1.0`, `mean_agentic_latency_ms=0.107`; Approach 4 verdicts `APPROVED=21`, `FLAGGED_FOR_INVESTIGATION=6`, `ESCALATED_TO_SIU=23`).
- [`result_analysis.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/Approch-1/evaluation/result_analysis.md): Textual analysis of evaluation findings.
- **Additional Validation & Profiling Reports:**
  - [Cross-paradigm report](cross_paradigm_validation.json) and [metrics CSV](cross_paradigm_metrics.csv) record 10,075 outputs from 775 workbook claims. The 675 held-out rows have zero training overlap. The balanced 100-case demo has 69 training rows.
  - [Live checks](live_system_validation.json) passed 40 of 40, including 12 varied synthetic scenarios, the 20-row batch demo and the separate six-stage Agentic service. [Integration checks](webapp_validation.json) passed 52 of 52. [Browser walkthrough](browser_validation.json) records both account-entry flows and live Groq failover after OpenRouter returned HTTP 429.
  - [Decision provider evidence](decision_provider_validation.json) records 27 offline checks and prior free OpenRouter probes. [Seed verification](seed_verification.json) records 100 paired bills, 1,300 model or policy outputs and 100 audits.
  - `latency_profile.json`: Warmed single-claim, P95, and 100-claim batch-amortized CPU latency measurements for all 6 classical models.

### Graphical Artifacts
- **Confusion Matrices:** `cm_RandomForest.png`, `cm_XGBoost.png`, `cm_GradientBoosting.png`, `cm_SVM.png`, `cm_LogisticRegression.png`, `cm_DenseMLP.png`.
- **ROC Curves:** `roc_RandomForest.png`, `roc_XGBoost.png`, `roc_GradientBoosting.png`, `roc_SVM.png`, `roc_LogisticRegression.png`, `roc_DenseMLP.png`.
- **PR Curves:** `pr_RandomForest.png`, `pr_XGBoost.png`, `pr_GradientBoosting.png`, `pr_SVM.png`, `pr_LogisticRegression.png`, `pr_DenseMLP.png`.
- **Feature Importance:** `feature_importance_RandomForest.png`, `feature_importance_XGBoost.png`, `feature_importance_GradientBoosting.png`, `feature_importance_DenseMLP.png`.
- **EDA Plots (`eda_plots/`):** 10 distribution plots (`age_distribution.png`, `claim_amount_by_target.png`, `income_vs_amount.png`, etc.).
