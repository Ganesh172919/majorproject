---
title: "System Card: Health Insurance Fraud Intelligence Platform"
description: Complete system-level card documenting multi-paradigm architecture, components, evaluation benchmarks, and governance limits.
quadrant: record
audience: [auditor, developer, security, evaluator]
owner: "@ramesh-athe"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["SUBMISSION_VERIFICATION_REPORT.md", "Approch-1/webapp/app.py"]
---

# System Card: Health Insurance Fraud Intelligence Platform

---

## 1. Purpose and Intended Use

The Health Insurance Fraud Intelligence Platform is an automated decision-support system designed to assist healthcare claims adjudicators, special investigation units (SIUs), and clinical auditors in detecting fraudulent billing patterns (such as upcoding, unbundling, and identity mismatch).

**Intended Users:** Health insurance claims adjusters, medical billing auditors, faculty examiners, and data science researchers.  
**Human-in-the-Loop Mandate:** In compliance with regulatory guidelines (GDPR Article 22, CMS guidelines), all automated classifications are advisory. Final denial of payment or criminal escalation requires human adjudicator review.

---

## 2. Out-of-Scope and Prohibited Use

- **Automated Claim Rejection Without Review:** The system must not be configured to auto-deny claims without human investigator sign-off.
- **Diagnostic Patient Care:** The system is an actuarial and billing fraud detector; it must not be used to make clinical triage decisions regarding patient treatment.
- **Unadjusted Out-of-Distribution Data:** Deployment to foreign healthcare systems with incompatible coding schemes without retraining.

---

## 3. System Components and Paradigm Matrix

| Component | Technology | Checkpoint / Pin | Primary Role | Card Link |
|---|---|---|---|---|
| Classical ML Champion | XGBoost 1.7+ | `Approch-1/models/xgboost.joblib` | Fast Tabular Fraud Classification | [XGBoost Card](classical-xgboost.md) |
| Deep Learning Champion | PyTorch TabTransformer | `Approch-2-DL/models/tabtransformer.pt` | Attention on Multi-Feature Interactions | [TabTransformer Card](dl-tabtransformer.md) |
| Anomaly Detector | PyTorch Autoencoder | `Approch-2-DL/models/autoencoder.pt` | Baseline Anomaly Reconstruction (Negative Result) | [Autoencoder Card](dl-autoencoder.md) |
| Forensic Consensus Agent | Agent K (7-Tool Graph) | `Approch-1/src/agent_k/` | Multi-Signal Deliberative Consensus | [Agent K Card](agent-k.md) |
| Deterministic Rule Chain | FastAPI 6-Agent Chain | `Approach-3-Agentic-AI/` | Bounded Ingestion, Scorer & XAI | [Agentic Service API](../../reference/api/agentic.md) |
| Clinical Decision Model | OpenRouter / Heuristics | `nvidia/nemotron-3.5-lightning:free` | Qualitative Adjudication & Rationale | [Decision Model Docs](../../explanation/ai/agent-orchestration.md) |

---

## 4. Empirical Benchmark Matrix (4,500 Claims Dataset)

Evaluated on `Health Insurance Fraud Claims.xlsx` ($N = 4,500$, $6.0\%$ fraud prevalence):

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

---

## 5. Known Limitations & Failure Modes

1. **Autoencoder Unsupervised Outlier Detection:** Achieved only $2.99\%$ F1-score due to subtle semantic fraud blending into the normal categorical manifold. (See [Failure Analysis](../../explanation/ai/failure-analysis.md)).
2. **Third-Party Rate Limits:** Cloud LLMs may exhaust free quotas during high-volume spikes. Mitigated by automatic fallback to local deterministic heuristics.

**Evidence:** `SUBMISSION_VERIFICATION_REPORT.md`, `Approch-1/webapp/app.py`, `Approch-2-DL/results/`
