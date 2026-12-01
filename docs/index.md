---
title: Documentation Hub — Health Insurance Fraud Intelligence Platform
description: Central navigation portal, persona guides, architecture blueprints, and complete technical reference.
quadrant: reference
audience: [developer, operator, api-consumer, security, auditor, contributor]
owner: "@ramesh-athe"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["SUBMISSION_VERIFICATION_REPORT.md", "documentation/README.md"]
---

# Documentation Hub: Health Insurance Fraud Intelligence Platform

> **System Summary:**  
> The Health Insurance Fraud Intelligence Platform is an academic and enterprise-grade claims adjudication system developed for IIIT Dharwad B.Tech Mini-Project 2. It integrates four complementary paradigms: Classical Machine Learning (6 classifiers, XGBoost champion $F_1 = 0.9877$), Tabular Deep Learning (5 PyTorch architectures, TabTransformer champion $F_1 = 0.9091$), Autonomous Agentic AI ("Agent K" 7-tool consensus graph and 6-agent chain), and an LLM Clinical Decision Model pairing OpenRouter free reasoning models with deterministic heuristic failover. The system is served via a Node.js Express BFF Gateway (`:3000`) and a React 19 Vite SPA (`:5173`) with zero console errors.

---

## 1. Persona Navigation Matrix

| I am a... | I want to... | Start Here |
|---|---|---|
| **New Developer** | Run the complete platform on my local machine in 15 minutes | [Getting Started Tutorial](tutorials/getting-started.md) |
| **Project Evaluator** | Run a synthetic claim through all four approaches in the research portal | [Local Research Portal Demo](tutorials/run-local-portal-demo.md) |
| **Project Evaluator** | Evaluate a benchmark portfolio and export the results | [Run Batch Triage](how-to/ai/run-batch-triage.md) |
| **Claims Adjuster / Auditor** | Walk through an end-to-end claim fraud evaluation | [First Fraud Investigation Tutorial](tutorials/first-fraud-investigation.md) |
| **Claims Adjuster / Auditor** | Run a decision follow-up and retrieve the saved claim evidence | [Review a Saved Claim](how-to/ai/review-saved-claim.md) |
| **Full-Stack Contributor** | Add a new field, rule, or model across the stack | [Build Your First Feature](tutorials/build-your-first-feature.md) |
| **API Consumer** | Call the Express Gateway and ML Inference microservices | [API Gateway Reference](reference/api/gateway.md) |
| **Systems Architect** | Understand the multi-tier microservice topology and contracts | [Architecture Overview](explanation/architecture/overview.md) |
| **Machine Learning Engineer** | Inspect the 29-feature contract and PyTorch models | [29-Feature Contract Reference](reference/ai/29-feature-contract.md) |
| **Security Reviewer** | Review STRIDE threat models and OWASP LLM 2025 mitigations | [STRIDE Threat Model](records/threat-models/system-stride.md) |
| **AI Governance Auditor** | Examine dataset provenance, model cards, and failure modes | [System Card](records/model-cards/system-card.md) |
| **On-Call Operator** | Diagnose service outages, port conflicts, or latency spikes | [Incident Runbooks](runbooks/index.md) |

---

## 2. Architecture at a Glance

```mermaid
flowchart TB
    User([Claims Adjuster / Auditor]) -->|Port 5173| Web[React 19 SPA Dashboard]
    Web -->|Port 3000| Gateway[Node.js Express BFF Gateway]
    Gateway -->|Port 8000| ML[FastAPI ML Microservice]
    Gateway -->|Port 8020| Agentic[FastAPI Agentic Service]
    Gateway -->|Port 8001| Hub[Approach 1 Research Hub]
    Hub --> DB[(SQLite: claims_decision.db)]
    Hub --> LLM{{OpenRouter / Gemini / Groq / Fallback Rules}}
```

---

## 3. How These Docs Are Organised (Diátaxis Framework)

This documentation suite is organized around the **Diátaxis framework**, which structures technical content into four distinct quadrants based on the reader's intent:

1. **[Tutorials](tutorials/getting-started.md)** (Learning-oriented): Step-by-step practical lessons guiding beginners to complete working results with zero digressions.
2. **[How-To Guides](how-to/operate/deploy-services.md)** (Task-oriented): Focused recipes solving real-world development, operational, and AI tasks.
3. **[Reference](reference/configuration.md)** (Information-oriented): Precise technical specifications of APIs, environment variables, database schemas, and feature contracts.
4. **[Explanation](explanation/architecture/overview.md)** (Understanding-oriented): Discussions of architectural concepts, trade-offs, target leakage prevention, and model design decisions.

In addition, **[Records](records/model-cards/system-card.md)** hold governance artifacts (ADRs, Model Cards, Datasheets, Threat Models), and **[Runbooks](runbooks/index.md)** provide step-by-step triage procedures for operators.

---

## 4. Existing Documents (Preserved Baseline Documentation)

In strict accordance with preservation rules, all 145 baseline documentation files remain intact at their original paths. They are categorized below:

### Master Catalogs & Reports
- [**`SUBMISSION_VERIFICATION_REPORT.md`**](../SUBMISSION_VERIFICATION_REPORT.md) — Comprehensive submission verification dashboard.
- [**`documentation/README.md`**](../documentation/README.md) — Master documentation hub.
- [**`documentation/MASTER_FILE_BY_FILE_DOCUMENTATION.md`**](../documentation/MASTER_FILE_BY_FILE_DOCUMENTATION.md) — Exhaustive file-by-file specification.

### Per-File Engineering Reference Manuals (`documentation/file_reference/`)
- [`00_FILE_INDEX.md`](../documentation/file_reference/00_FILE_INDEX.md) — Canonical file index and crosswalk.
- [`01_ROOT_AND_DOCS_FILES.md`](../documentation/file_reference/01_ROOT_AND_DOCS_FILES.md) — Root configuration and workbook specs.
- [`02_APPROACH_1_FILES.md`](../documentation/file_reference/02_APPROACH_1_FILES.md) — Classical ML modules, webapp, scripts.
- [`03_APPROACH_2_FILES.md`](../documentation/file_reference/03_APPROACH_2_FILES.md) — PyTorch scripts and model checkpoints.
- [`04_APPROACH_3_FILES.md`](../documentation/file_reference/04_APPROACH_3_FILES.md) — Standalone agentic microservice and clinical rules.
- [`05_BACKEND_FILES.md`](../documentation/file_reference/05_BACKEND_FILES.md) — Express API gateway and auth proxy.
- [`06_FRONTEND_FILES.md`](../documentation/file_reference/06_FRONTEND_FILES.md) — React 19 SPA dashboard and feature views.
- [`07_ML_SERVICE_FILES.md`](../documentation/file_reference/07_ML_SERVICE_FILES.md) — FastAPI inference microservice schemas and services.
- [`08_SUBMISSION_FILES.md`](../documentation/file_reference/08_SUBMISSION_FILES.md) — Standalone browser laboratory and deliverables.

### System & Architectural Engineering Guides (`documentation/guides/`)
- [`01_SYSTEM_ARCHITECTURE.md`](../documentation/guides/01_SYSTEM_ARCHITECTURE.md) — Microservice topology and port allocations.
- [`02_DATASET_AND_FEATURE_ENGINEERING.md`](../documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md) — Target leakage controls and feature engineering.
- [`03_APPROACH_1_CLASSICAL_ML.md`](../documentation/guides/03_APPROACH_1_CLASSICAL_ML.md) — Classical estimators and XAI waterfall.
- [`04_APPROACH_2_DEEP_LEARNING.md`](../documentation/guides/04_APPROACH_2_DEEP_LEARNING.md) — PyTorch tabular architectures.
- [`05_APPROACH_3_AGENTIC_AI.md`](../documentation/guides/05_APPROACH_3_AGENTIC_AI.md) — Agent K and 6-agent forensic chain.
- [`06_BACKEND_GATEWAY_NODE_API.md`](../documentation/guides/06_BACKEND_GATEWAY_NODE_API.md) — Gateway proxy and scrypt fallback store.
- [`07_FRONTEND_WEB_DASHBOARD.md`](../documentation/guides/07_FRONTEND_WEB_DASHBOARD.md) — Frontend component hierarchy and styles.
- [`08_ML_INFERENCE_MICROSERVICE.md`](../documentation/guides/08_ML_INFERENCE_MICROSERVICE.md) — FastAPI inference microservice.
- [`09_SUBMISSION_STANDALONE_LABORATORY.md`](../documentation/guides/09_SUBMISSION_STANDALONE_LABORATORY.md) — Zero-dependency browser laboratory.
- [`10_FILE_BY_FILE_CATALOG.md`](../documentation/guides/10_FILE_BY_FILE_CATALOG.md) — Master file-by-file encyclopedia.
- [`11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`](../documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md) — Startup runbook and troubleshooting.

### Submission Deliverables & Viva Guides
- [`submission/deliverables/PROJECT_LOGBOOK.md`](../submission/deliverables/PROJECT_LOGBOOK.md) — Project sprint timeline and development ledger.
- [`submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md`](../submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md) — 40 comprehensive viva defense Q&A.

**Evidence:** `docs/_meta/inventory.txt`, `documentation/README.md`, `SUBMISSION_VERIFICATION_REPORT.md`

---

## 5. Production Technical Reference Directory

### Model Cards (`docs/records/model-cards/`)
- [**System Card**](records/model-cards/system-card.md) — Multi-paradigm system-level specification and governance card.
- [**XGBoost**](records/model-cards/classical-xgboost.md) — Overall champion gradient-boosted decision tree ($F_1 = 0.9877$).
- [**Random Forest**](records/model-cards/classical-randomforest.md) — Bagging ensemble of 300 trees with uncertainty quantification.
- [**HistGradientBoosting**](records/model-cards/classical-histgradientboosting.md) — Histogram-binned gradient boosting classifier.
- [**DenseMLP**](records/model-cards/classical-densemlp.md) — Scikit-learn multi-layer perceptron.
- [**Support Vector Machine**](records/model-cards/classical-svm.md) — RBF kernel classifier with Platt probability scaling.
- [**Logistic Regression**](records/model-cards/classical-logisticregression.md) — L2-regularized linear baseline with odds ratios.
- [**TabTransformer**](records/model-cards/dl-tabtransformer.md) — Deep learning champion with self-attention ($F_1 = 0.9091$).
- [**CNN1D**](records/model-cards/dl-cnn1d.md) — 1D convolutional neural network on tabular sequences ($F_1 = 0.9091$).
- [**ResidualMLP**](records/model-cards/dl-residualmlp.md) — Deep residual network with skip connections ($F_1 = 0.8889$).
- [**PyTorch MLP**](records/model-cards/dl-mlp.md) — 2-layer tabular feed-forward neural baseline ($F_1 = 0.8696$).
- [**Autoencoder**](records/model-cards/dl-autoencoder.md) — Unsupervised reconstruction anomaly detector.
- [**Agent K**](records/model-cards/agent-k.md) — 7-tool deliberative forensic consensus orchestrator ($F_1 = 0.9756$).
- [**Approach 3 Chain**](records/model-cards/approach3-chain.md) — Deterministic 6-agent forensic pipeline with exact XAI attribution.
- [**Clinical Decision Model**](records/model-cards/decision-model.md) — Dual-mode LLM adjudication and heuristic failover engine.

### Architecture Decision Records (`docs/records/decisions/`)
- [**ADR-0000: Use MADR Format**](records/decisions/0000-use-madr.md)
- [**ADR-0001: Leakage-Free 29-Feature Contract**](records/decisions/0001-leakage-free-29-feature-contract.md)
- [**ADR-0002: Decoupled Express BFF Gateway**](records/decisions/0002-decoupled-express-bff-gateway.md)
- [**ADR-0003: Dual-Case Pydantic Validation**](records/decisions/0003-dual-case-pydantic-validation.md)
- [**ADR-0004: Tabular Deep Learning with PyTorch**](records/decisions/0004-tabular-deep-learning-with-pytorch.md)
- [**ADR-0005: Deterministic Clinical Rule Fallback**](records/decisions/0005-deterministic-clinical-rule-fallback.md)
- [**ADR-0006: Zero-Dependency Client-Side Lab**](records/decisions/0006-zero-dependency-client-side-lab.md)
- [**ADR-0007: Multi-Provider LLM Cascade & Local Fallback**](records/decisions/0007-llm-provider-cascade-with-local-fallback.md)
- [**ADR-0008: React 19 + Vite + TypeScript Dashboard**](records/decisions/0008-react19-vite-spa-frontend.md)
- [**ADR-0009: Scrypt-Based Dual Session Auth (No JWT)**](records/decisions/0009-scrypt-dual-auth-no-jwt.md)
- [**ADR-0010: Cost-Sensitive Loss Weighting (w = 15.67)**](records/decisions/0010-smote-class-imbalance-strategy.md)

### Technical Reference & Operations
- [**API Reference: Submission Lab (:8080)**](reference/api/submission-lab.md)
- [**Prompt Registry**](reference/ai/prompts.md)
- [**Evaluation Metrics Reference**](reference/ai/evaluation-metrics.md)
- [**Multi-Paradigm Evaluation Plan**](records/evaluations/evaluation-plan.md)
- [**Service Level Objectives (SLOs)**](reference/slo.md)
- [**Environments and Deployment Targets**](reference/environments.md)
- [**Roles and Permissions Matrix**](reference/permissions.md)
- [**Domain Model and Fraud Typology**](explanation/concepts/domain-model.md)
- [**Security Trust Boundaries and Data Flows**](explanation/security/trust-boundaries.md)
- [**Technical Glossary Supplement**](reference/glossary-supplement.md)

