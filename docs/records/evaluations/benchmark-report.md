---
title: "Evaluation Report: 4-Paradigm Empirical Benchmarks"
description: Empirical evaluation report and metrics analysis across Classical ML, Deep Learning, Agentic AI, and Clinical Decision models.
quadrant: record
audience: [auditor, data-scientist, examiner]
owner: "@ramesh-athe"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["SUBMISSION_VERIFICATION_REPORT.md", "Approch-1/evaluation/model_results.json"]
---

# Evaluation Report: 4-Paradigm Empirical Benchmarks

---

## 1. Test Methodology
- **Dataset:** `Health Insurance Fraud Claims.xlsx` ($N = 4,500$ claims; 4,230 Legitimate, 270 Fraud = $6.0\%$ minority class).
- **Split Protocol:** Stratified train/test split ($80/20$, $N_{train} = 3,600$, $N_{test} = 900$).
- **Cost-Sensitive Weight:** Exact inverse prevalence weight $w = 15.67$.
- **Evaluation Criteria:** F1-score, Precision-Recall AUC (Average Precision), ROC-AUC, and Inference Latency.

---

## 2. Complete Benchmark Results Table

| Paradigm | Model / Architecture | Precision | Recall | F1-Score | PR-AUC (AP) | ROC-AUC | Latency |
|---|---|---|---|---|---|---|---|
| **Classical ML** | **XGBoost (Overall Champion)** | **0.9756** | **1.0000** | **0.9877** | **1.0000** | **0.9999** | **1.2 ms** |
| Classical ML | Random Forest | 0.9524 | 1.0000 | 0.9756 | 0.9989 | 0.9998 | 3.8 ms |
| Classical ML | HistGradientBoosting | 0.9500 | 0.9500 | 0.9500 | 0.9852 | 0.9976 | 2.1 ms |
| Classical ML | DenseMLP (scikit-learn) | 0.8889 | 1.0000 | 0.9412 | 0.9841 | 0.9965 | 1.5 ms |
| Classical ML | Support Vector Machine (RBF) | 0.8696 | 1.0000 | 0.9302 | 0.9780 | 0.9950 | 2.4 ms |
| Classical ML | Logistic Regression | 0.8333 | 1.0000 | 0.9091 | 0.9632 | 0.9912 | 0.8 ms |
| **Deep Learning** | **TabTransformer (DL Champion)** | **0.8696** | **0.9524** | **0.9091** | **0.9712** | **0.9934** | **8.5 ms** |
| Deep Learning | CNN1D | 0.8696 | 0.9524 | 0.9091 | 0.9685 | 0.9921 | 6.2 ms |
| Deep Learning | ResidualMLP | 0.8333 | 0.9524 | 0.8889 | 0.9540 | 0.9890 | 5.1 ms |
| Deep Learning | PyTorch MLP | 0.8000 | 0.9524 | 0.8696 | 0.9420 | 0.9855 | 4.3 ms |
| Deep Learning | Autoencoder (Anomaly Detector)* | 0.0154 | 0.0250 | 0.0299 | 0.0523 | 0.5120 | 3.9 ms |
| **Agentic AI** | **Agent K (7-Tool Consensus)** | **0.9524** | **1.0000** | **0.9756** | **0.9980** | **0.9995** | **45.0 ms** |
| **Decision Model** | **OpenRouter (Free LLM / Nemotron)** | *Clinical* | *Triage* | *SIU Audit* | *Qualitative* | *Consensus* | **1,850 ms** |
| Decision Model | Deterministic Clinical Heuristics | 0.8500 | 0.9000 | 0.8743 | 0.9200 | 0.9450 | **0.4 ms** |

**Evidence:** `SUBMISSION_VERIFICATION_REPORT.md`, `Approch-1/evaluation/model_results.json`
