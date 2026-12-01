---
title: "Model Card: XGBoost Tabular Classifier (Overall Champion)"
description: Technical model card for the gradient-boosted decision tree classifier achieving 0.9877 F1-score.
quadrant: record
audience: [ml-engineer, data-scientist, auditor]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/models/xgboost.joblib", "Approch-1/src/models/"]
---

# Model Card: XGBoost Tabular Classifier (Overall Champion)

---

## 1. Model Details
- **Architecture:** Gradient-Boosted Decision Trees (XGBoost)
- **Primary Checkpoint:** `Approch-1/models/xgboost.joblib`
- **Framework:** `xgboost` 1.7+ / `scikit-learn`
- **Hyperparameters:**
  - `n_estimators`: 300
  - `max_depth`: 6
  - `learning_rate`: 0.05
  - `subsample`: 0.8
  - `colsample_bytree`: 0.8
  - `scale_pos_weight`: 15.67 (Exact inverse class ratio: $4230 / 270$)

---

## 2. Quantitative Performance (Holdout Test Set)

- **Precision:** 0.9756 (97.56%)
- **Recall:** 1.0000 (100.0% — caught all fraudulent claims in test set)
- **F1-Score:** **0.9877**
- **PR-AUC (Average Precision):** **1.0000**
- **ROC-AUC:** **0.9999**
- **Inference Latency:** 1.2 ms

---

## 3. Input & Output Contract
- **Input:** 29-feature numerical vector (StandardScaled continuous variables + one-hot encoded categories).
- **Target Leakage Safeguard:** `ClaimStatus` strictly excluded.
- **Output:** Calibrated fraud probability $P(y=1 | x) \in [0.0, 1.0]$. Default classification threshold $\theta = 0.50$.

**Evidence:** `Approch-1/models/xgboost.joblib`, `SUBMISSION_VERIFICATION_REPORT.md`
