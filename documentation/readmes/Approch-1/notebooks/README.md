# Approach 1 Exploratory & Diagnostic Notebooks (`Approch-1/notebooks/`)

## 1. Directory Overview

This directory contains Jupyter notebooks used for individual model prototyping, hyperparameter experimentation, diagnostic evaluation, and explainability exploration.

---

## 2. Notebook Inventory

| Notebook File | Focus Model / Workflow | Description |
|---|---|---|
| `01_LogisticRegression.ipynb` | Logistic Regression | Regularization path exploration (L1 vs. L2), class weighting effects, and Platt probability scaling. |
| `02_RandomForest.ipynb` | Random Forest | Tree depth analysis, out-of-bag error rate progression, and Mean Decrease in Impurity (MDI). |
| `03_XGBoost.ipynb` | XGBoost Booster | Learning rate schedules, `scale_pos_weight` tuning, and gradient boosting diagnostic curves. |
| `04_SupportVectorMachine.ipynb` | Support Vector Machine | RBF kernel gamma calibration, decision boundary margin analysis, and support vector sparsity. |
| `05_HistGradientBoosting.ipynb` | Histogram Boosting | Numerical binning evaluation (256 integer bins) and execution throughput comparisons. |
| `06_Tabular_Deep_Learning_MLP.ipynb` | Scikit-Learn `DenseMLP` | Tabular neural network prototyping (`128-64-32` ReLU), regularization effects, and loss convergence. |
| `07_Master_Benchmark_and_XAI.ipynb` | Master Benchmark & XAI | Side-by-side ROC/PR curve comparisons, Brier calibration plots, and permutation/baseline XAI charts. |

---

## 3. Execution Environment
Open and execute using JupyterLab or VSCode with the configured Python kernel (`python -m ipykernel install --user --name mini-project`).
