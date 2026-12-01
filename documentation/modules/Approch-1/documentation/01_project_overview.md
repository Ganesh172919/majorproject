# Project Overview & Production Architecture

[Documentation index](../../../../Approch-1/documentation/README.md)

## Objective

Classify medical insurance claims as `Fraud` or `Legitimate` using structured intake information, explain individual decision drivers through Explainable AI (XAI), and synthesize legal and clinical verdicts using a Tier-2 Multi-Provider Large Language Model (LLM) Adjudication Agent.

The project evaluates four architectural paradigms on 4,500 empirical claims from `Health Insurance Fraud Claims.xlsx`:
1. **Classical Machine Learning (Approach 1):** XGBoost, Random Forest, HistGradientBoosting, Logistic Regression, and Support Vector Machines.
2. **Tabular Deep Learning (Approach 2):** DenseMLP, ResidualMLP, 1D-CNN, TabTransformer, and Unsupervised Autoencoder.
3. **Autonomous Multi-Agent AI (Approach 3):** Collaborative ingestion, validation, risk scoring, and XAI explanation pipeline.
4. **Tier-2 Decision Intelligence:** Multi-provider LLM decision engine (OpenRouter, Groq, Google Gemini `gemini-3.5-flash-lite`, Fireworks) with automated circuit-breaker failover to a deterministic clinical heuristic engine.

---

## Research Team & Institutional Affiliation

- **Institution:** Indian Institute of Information Technology (IIIT) Dharwad
- **Department:** Department of Data Science and Artificial Intelligence (Academic Year 2026)
- **Student Researchers:**
  - **J. Ganesh** (Roll No: `23BDS024` · Email: `23bds024@iiitdwd.ac.in`)
  - **B. Varshith** (Roll No: `23BDS011` · Email: `23bds011@iiitdwd.ac.in`)
  - **M. Jagadeshwar** (Roll No: `23BDS033` · Email: `23bds033@iiitdwd.ac.in`)
- **Faculty Guide & Supervisor:**
  - **Prof. Ramesh Athe** (Faculty of Data Science & AI · Email: `ramesh@iiitdwd.ac.in`)

---

## Production System Architecture

```mermaid
flowchart TD
    A["Raw Intake Claims (JSON / EDI 837)"] --> B["Pre-Adjudication Hygiene & ID Removal"]
    B --> C["29-Feature Transformation Contract"]
    C --> D["Tier-1 ML/DL Inference Engine (6 Models)"]
    D --> E["Consensus Risk & XAI Waterfall Attribution"]
    E --> F["Tier-2 Multi-Provider Decision Agent"]
    F --> G{"API Health & Circuit Breaker"}
    G -->|"Level 1"| H["OpenRouter LLM (Hermes / Qwen)"]
    G -->|"Level 2"| I["Groq LPU (Llama-3.3-70B)"]
    G -->|"Level 3"| J["Fireworks AI (Llama-3.1-8B)"]
    G -->|"Level 4"| K["Clinical Heuristic Engine (CMS Rules)"]
    H --> L["Structured Adjudication Verdict & Actions"]
    I --> L
    J --> L
    K --> L
    L --> M["SQLite Relational Ledger (claims_decision.db)"]
    L --> N["Interactive Web Dashboards (Ports 8001 & 5173)"]
```

---

## Folder Layout & Deliverables

```text
Approch-1/
  README.md                    Project entry point
  documentation/               Maintained engineering documentation & technical reports
    APPROACH_1_TECHNICAL_REPORT.pdf  Official 583 KB institutional technical report
    RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md  Comprehensive research progress report
  database/                    SQLite database and benchmark billing assets
    claims_decision.db         Relational ledger: users, claims, evaluations, audits
    benchmark_bills/           100 Core BILL_BENCH PDFs (+50 Indian PDFs in extra_cohort/)
  data/raw/                    Supplied Excel workbook (SHA-256 verified)
  data/processed/              CSV splits, NPY matrices, preprocessor.joblib, feature names
  models/                      Six fitted joblib estimators (including DenseMLP)
  evaluation/                  Benchmark matrices, cross-validation metrics, 14 publication figures
  paper/                       Academic publication assets
    IEEE_RESEARCH_PAPER.pdf    Full 10-Page IEEE Transactions research paper (1.36 MB)
    IEEE_RESEARCH_PAPER.md     Complete Markdown publication manuscript
    ieee_paper.tex             IEEEtran LaTeX source code
    references.bib             BibTeX bibliography (18 citations)
    figures/                   High-resolution 300 DPI figures
  scripts/                     Automated pipeline, training, seeding, PDF generators, test suites
  src/                         Core modular engine (pipeline, preprocessor, models, xai, decision_model)
  webapp/                      Dedicated Research Web Application (FastAPI + Jinja2 + Chart.js)
```

---

## Live Web Services & Port Allocation

1. **Dedicated Approach 1 Research Portal:** `http://127.0.0.1:8001` (FastAPI, Jinja2, Tailwind, Chart.js, 100-bill modal viewer).
2. **Unified 3-Tier Enterprise Web Platform:**
   - **Frontend:** `http://localhost:5173` (React 19 + TypeScript).
   - **Backend API Gateway:** `http://localhost:3000` (Node.js Express + TypeScript).
   - **FastAPI ML Service:** `http://localhost:8000` (Python FastAPI ML inference).

**Evidence:** `Approch-1/src/config.py`, `Approch-1/src/decision_model.py`, `Approch-1/webapp/app.py`, `backend/node-api/src/server.ts`, `ml-service/app/main.py`.

---

## Original October 2026 Baseline Documentation (Preserved Intact)

> **Superseded / Extended (verified 2026-11-11):** The original offline classical-only project overview below is preserved verbatim; the expanded November 2026 architecture (`DenseMLP`, 4-paradigm integration, `:8001` FastAPI portal, `paper/`, and `webapp/`) is documented in the sections above.

# Project overview

Classify a medical insurance claim as `Fraud` or `Legitimate` using structured claim information. The intended use is to prioritize claims for human review. A model score alone does not establish that fraud occurred.

The project compares five classical classifiers on one supplied Excel workbook. `ClaimLegitimacy` is encoded as `Fraud = 1` and `Legitimate = 0`. The models expose class predictions and `predict_proba` scores; there is no separate probability calibration audit in this approach.

## Project context

Institution: IIIT Dharwad, B.Tech in Data Science and AI. Faculty adviser: Prof. Ramesh Athe. Team recorded in the project: B Varshith (23BDS011), M Jagadeshwar (23BDS033), and J Ganesh (23BDS024). The repository assigns Approach 1 ownership to Ganesh.

Related components live in `Approch-2-DL/` and `Approach-3-Agentic-AI/`. This documentation covers Approach 1 and its actual shared preprocessing dependency.

## Implemented offline workflow

```mermaid
flowchart TD
    A[Supplied Excel workbook] --> B[Date expansion and column exclusion]
    B --> C[Stratified train / validation / test split]
    C --> D[Fit scaler and encoder on training data]
    D --> E[29-column processed matrices]
    E --> F[Train five classical classifiers]
    F --> G[Validation and test metrics]
    G --> H[Select model by validation F1]
    F --> I[Saved joblib models and evaluation figures]
```

The numeric scaler and categorical encoder are stored together in a fitted `ColumnTransformer`. Training uses the saved numeric matrices, while new claims must first pass through this transformer using named columns.

## Folder layout

```text
Approch-1/
  README.md                    Project entry point
  documentation/               Maintained documentation
  docs/                        Compatibility links and architecture illustrations
  data/raw/                    Supplied Excel workbook copy
  data/processed/              CSV splits, NPY matrices, transformer, feature names
  scripts/                     Six preprocessing, training, and reporting helpers
  models/                      Five fitted joblib estimators
  evaluation/                  Metrics, selected-model name, curves, error analysis
    eda_plots/                 Ten exploratory figures
  logs/                        Saved training metadata
  notebooks/                   Five generated notebook templates
  requirements.txt             Declared Python dependencies
```

## Integration boundary

The code in `ml-service/app/services/mlp_service.py` loads `Approch-1/data/processed/preprocessor.joblib` read-only. It checks the transformer's output order against `Approch-2-DL/results/processed/feature_names.txt`, then loads the Approach 2 MLP checkpoint. Its `/predict` response identifies the MLP and marks its score as uncalibrated.

There is no classical-model HTTP endpoint under Approach 1 in this checkout. Use the [local inference example](06_setup_and_usage.md) to run a saved classical model. Architecture illustrations under `docs/images/` include broader design concepts and are not evidence that all pictured services are implemented.
