# Health Insurance Fraud Intelligence Platform
## Master Technical Documentation & Research Compendium

> **Project:** Mini-Project 2 — Health Insurance Claim Fraud Detection  
> **Authors:** J. Ganesh (23BDS024), B. Varshith (23BDS011), M. Jagadeshwar (23BDS033)  
> **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
> **Institution:** Indian Institute of Information Technology (IIIT) Dharwad  
> **Academic Session:** 2026  
> **Classification:** Production-Grade Engineering & Research-Ready Adjudication System

---

## 1. Executive Summary

Healthcare insurance fraud constitutes an escalating global crisis, draining billions of dollars annually from healthcare systems, driving up premium rates for policyholders, and impeding legitimate patient access to critical medical procedures. In real-world adjudication environments, fraud detection algorithms encounter severe challenges:
1. **Severe Class Imbalance:** Fraud prevalence is inherently scarce ($\approx 6.0\%$ in raw clinical claim submissions). Standard classification accuracy is misleading—a trivial zero-rule classifier achieves 94.0% accuracy while failing 100% of fraud cases.
2. **Asymmetric Error Costs:** An undetected fraudulent claim (False Negative) results in direct financial payout losses (average cost $C_{FN} \approx \$10,000$), whereas flagging a legitimate claim for investigative review (False Positive) incurs only a nominal desk-audit overhead ($C_{FP} \approx \$150$).
3. **Data Leakage & Feature Generalization:** Post-adjudication status indicators must be removed at intake, and upstream cohort cluster tags must be ablated to verify real-world generalization.
4. **Clinical Explainability & Regulatory Compliance:** Under CMS, HIPAA, and GDPR regulations, automated claim denials must provide auditable, transparent clinical justifications rather than opaque black-box verdicts.

To address these challenges, this platform unifies **three distinct paradigms**:
- **Approach 1 (Classical Machine Learning & Adjudication Engine):** Five rigorously tuned algorithms (`RandomForest`, `XGBoost`, `GradientBoosting`, `LogisticRegression`, `SVM` plus tabular `DenseMLP` benchmark), cost-sensitive threshold optimization, permutation importance & directional baseline-deviation XAI (`explain_single_claim()`), SQLite audit persistence, clinical document verification, and a resilient multi-provider LLM clinical reasoning cascade.
- **Approach 2 (Deep Learning Architectures):** Five specialized neural networks implemented in PyTorch (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, and an unsupervised reconstruction `Autoencoder`), evaluated under class-weighted BCE loss and optimized for Precision-Recall Area Under Curve (PR-AUC).
- **Approach 3 (Agentic AI Chain-of-Custody):** A multi-agent orchestration pipeline (`ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer`) generating an immutable step-by-step diagnostic audit trail for forensic transparency.
- **Unified Full-Stack Web Platform:** A modern React + TypeScript dashboard with Vite, a high-throughput Node.js Express Gateway, and a high-performance Python FastAPI ML microservice.
- **Standalone Submission & In-Browser Laboratory:** A zero-dependency research laboratory capable of executing parameter-level neural and decision-tree inference directly inside client web browsers using pure JavaScript (`engine.mjs`), alongside automated Word/PowerPoint publication artifact compilers.

---

## 2. Master Documentation Directory Map

This documentation suite provides deep, file-by-file technical and research documentation across the entire project:

| Document | Focus Area | Key Coverage |
|---|---|---|
| [**01. System Architecture**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/01_SYSTEM_ARCHITECTURE.md) | Enterprise Topology | 3-tier production topology, data flows, port mappings, microservice boundaries, proxy chains, and web ecosystems. |
| [**02. Dataset & Feature Engineering**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md) | Data Contracts & Preprocessing | 19 raw columns (17 modeled/dropped inputs + `ClaimID` + `IsFraudulent`), missingness analysis, 29-feature baseline contract, 28-feature intake contract, 27-feature no-amount ablation, and chronological temporal split. |
| [**03. Approach 1: Classical ML**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/03_APPROACH_1_CLASSICAL_ML.md) | Tabular ML & Clinical Engine | Scikit-learn/XGBoost pipelines, cost-sensitive threshold search, permutation & baseline-deviation XAI, SQLite WAL persistence, document verification, and multi-key LLM failover. |
| [**04. Approach 2: Deep Learning**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/04_APPROACH_2_DEEP_LEARNING.md) | PyTorch Neural Architectures | PyTorch implementations of MLP, ResidualMLP, CNN1D, TabTransformer, and Autoencoder; class-weighted loss, learning curves, and reconstruction thresholds. |
| [**05. Approach 3: Agentic AI**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/05_APPROACH_3_AGENTIC_AI.md) | Multi-Agent Orchestration | `v0.2.0` 6-agent chain-of-custody pipeline (`ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer` $\rightarrow$ `decision-policy` $\rightarrow$ `audit`), clinical validation rules, and exact additive rule XAI. |
| [**06. Backend Gateway (Node.js)**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/06_BACKEND_GATEWAY_NODE_API.md) | Express Gateway Architecture | TypeScript proxy server, `/api/dl/predict`, `/api/ml/predict`, `/agentic/predict`, `/api/chat`, error propagation, and benchmark result endpoints. |
| [**07. Frontend Web Dashboard**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/07_FRONTEND_WEB_DASHBOARD.md) | React Single-Page Application | Component tree, Vite configuration, interactive pages (`HomePage`, `ClassicalMLPage`, `DLPage`, `AgenticPage`), risk gauge, and design system. |
| [**08. ML Inference Microservice**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/08_ML_INFERENCE_MICROSERVICE.md) | FastAPI Serving Layer | Model loading, LRU caching, thread safety, Pydantic schemas, classical and deep learning inference routes, and health probes. |
| [**09. Submission Laboratory**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/09_SUBMISSION_STANDALONE_LABORATORY.md) | Standalone Bundle & Browser Engine | Zero-dependency browser inference engine (`engine.mjs`), four experimental split regimes, automated `.docx` and `.pptx` document builders, and parity verification. |
| [**10. File-by-File Catalog**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/10_FILE_BY_FILE_CATALOG.md) | Complete Technical Encyclopedia | Line-by-line, exhaustive index of **every single file** across all directories in the repository with purpose, inputs, outputs, and operational role. |
| [**11. Operations & Runbook**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md) | Production Runbook & Testing | Multi-terminal run commands, API curl/PowerShell verification scripts, stress-testing results, containerization guidelines, and troubleshooting. |

### Deep-Dive File-by-File Module Specifications

| Module Specification | Directory Covered | Detailed File Coverage |
|---|---|---|
| [**Root & Docs File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_ROOT_AND_DOCS.md) | `/` & `docs/` | Complete specification of all `8` root artifacts (`README.md`, `DECISIONS.md`, `PROJECT_PROGRESS.md`, `.env`, `.gitignore`, `.xlsx`, `.pdf`, `.docx`) and all `21` guides inside `docs/`. |
| [**Frontend File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_FRONTEND.md) | `frontend/` | Exhaustive specification of `App.tsx`, `main.tsx`, `types.ts`, `vite.config.ts`, all pages, components, agentic suite, hooks, and CSS modules. |
| [**Backend File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_BACKEND.md) | `backend/node-api/` | Detailed spec for `server.ts`, `routes/health.ts`, `routes/ml.ts`, `routes/chat.ts`, `agentic/predict.ts`, `shared/schemas.ts`, and build config. |
| [**ML Microservice File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_ML_SERVICE.md) | `ml-service/` | Complete breakdown of `main.py`, `api/predictions.py`, `schemas/claims.py`, `classical_service.py`, `dl_service.py`, `mlp_service.py`, and `smoke_test.py`. |
| [**Approach 1 File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_1.md) | `Approch-1/` | Exhaustive guide to all files in `src/` (including `auth_and_chat.py`, `indian_agentic_seeder.py`), `src/models/`, `scripts/`, `webapp/` (`41` routes, offline `/static/`), `database/` (`100` core + `50` `extra_cohort/` PDFs), `paper/`, and `evaluation/`. |
| [**Approach 2 File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_2.md) | `Approch-2-DL/` | Exhaustive guide to `dl_common.py`, `submission_models.py`, `dl_advanced_models.py`, trainers, evaluators, checkpoints, and results. |
| [**Approach 3 File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_3.md) | `Approach-3-Agentic-AI/` | Full documentation of `run_agentic.py`, `app/main.py`, `app/api/predict.py`, and `app/services/xai_service.py`. |
| [**Submission File Specifications**](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_SUBMISSION.md) | `submission/` | Exhaustive documentation of `run_pipeline.py`, `export_browser.py`, `serve.py`, `check_browser.mjs`, `build_documents.py`, `build_presentation.mjs`, `engine.mjs`, and deliverables. |

---

## 2A. Complete Websites & HTML Portals Inventory (All 6 Web Interfaces)

| Website / HTML Portal | Stack & Entry Point | Default Port / Access | Purpose & Coverage |
|---|---|---|---|
| **1. Enterprise Production Dashboard** | React 18 + Vite 5 + TypeScript ([`frontend/src/App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx)) | `:5173` $\rightarrow$ Node `:3000` $\rightarrow$ FastAPI `:8000` | 4-tab unified SPA (`Overview`, `Classical ML`, `Deep Learning`, `Agentic AI`) + [`ExecutionLog`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) evaluating all 11 ML/DL models (`6` classical incl. `DenseMLP` + `5` PyTorch), 6 clinical rules / fallback stages, SVG `ScoreGauge`, `AuditTrail`, and 3-tier `/api/chat` copilot. |
| **2. Standalone Browser ML Laboratory** | Pure ES Modules ([`submission/website/dist/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/index.html), [`engine.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/engine.mjs)) | `:8080` (`python submission/scripts/serve.py`) or static hosting (`.openai/hosting.json`; note `START_DEMO.ps1` launches `:8001`) | Zero-dependency client-side mathematical inference across 8 ML/DL models & `baseline`/`intake` regimes (`\le 10^{-5}` JS-vs-Python parity). |
| **3. Clinical Adjudication Portal** | FastAPI + Jinja2 + offline Tailwind/Chart.js ([`Approch-1/webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py), [`index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/templates/index.html)) | `:8001` (`START_DEMO.ps1` / `run_webapp.py`) | `41`-route adjudication workspace (`33` in `app.py` + `8` in `auth_and_chat.py`) featuring 6-model + cross-paradigm consensus scoring, `150` benchmark bill PDFs (`100` core + `50` in `extra_cohort/`), OCR bill tampering verifier, PBKDF2 session auth, "Talk with All Models" chat (`user_chat_logs`), SQLite WAL persistence, batch triage, and ReportLab PDF dossiers. |
| **4. Master Interactive Docs Portal** | Searchable Static HTML/JS ([`docs/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/docs/index.html)) | Static file open (`docs/index.html`) | Sidebar-searchable master compendium covering system topology, 4 regimes, all model tables, and per-file documentation links. |
| **5. Historical Approach 1 HTML Report** | Static HTML Snapshot ([`Approch-1/docs/full_documentation.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/docs/full_documentation.html)) | Static file open (267 lines) | Preserved October 2026 project report HTML snapshot with historical deprecation banner redirecting to maintained Markdown docs. |
| **6. Archify Interactive Architecture Studio** | Interactive HTML/SVG Diagram ([`Approch-1/docs/archify/interactive.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/docs/archify/interactive.html)) | Static file open (460 lines, 28,383 B) | Preserved October 2026 interactive architecture explorer from initial design exploration. |

---

## 3. High-Level Technology Stack

```mermaid
flowchart TD
    subgraph Client Layer
        Browser["React 18 SPA (Vite + TypeScript)<br/>Port 5173"]
        BrowserLab["Standalone Browser Laboratory (Vanilla JS Engine)<br/>Port 8080 / Local File"]
    end

    subgraph API Gateway Layer
        NodeGateway["Node.js Express Gateway (TypeScript)<br/>Port 3000"]
    end

    subgraph Machine Learning Layer
        FastAPIML["Python ML Microservice (FastAPI + PyTorch + scikit-learn)<br/>Port 8000"]
        ClinicalPortal["Approach 1 Clinical Portal (FastAPI + Jinja2)<br/>Port 8001"]
        AgenticAPI["Python Agentic Service (FastAPI)<br/>Port 8020 (Standalone)"]
        StandaloneAPI["Submission FastAPI + Static Server<br/>Port 8080"]
    end

    subgraph Persistence & Models
        ClassicalArtifacts["Scikit-Learn & XGBoost (.joblib)<br/>Approch-1/models/"]
        DLArtifacts["PyTorch Checkpoints (.pt)<br/>Approch-2-DL/models/"]
        SQLiteDB["SQLite Database<br/>claims_decision.db"]
        LLMProviders["Multi-Provider LLM Cascade<br/>OpenRouter -> Groq -> Google Gemini -> Fireworks -> Heuristics"]
    end

    Browser -->|HTTP /api, /agentic| NodeGateway
    NodeGateway -->|Proxy /predict/ml, /predict/dl| FastAPIML
    ClinicalPortal -.->|Adjudication & XAI| SQLiteDB
    ClinicalPortal -.->|Reasoning Fallback| LLMProviders
    FastAPIML --> ClassicalArtifacts
    FastAPIML --> DLArtifacts
    BrowserLab --> StandaloneAPI
```

---

## 4. Key Performance Indicators & Benchmark Verification

The platform was subjected to rigorous empirical evaluation across the stratified held-out test split (675 samples: 40 fraud, 635 legitimate):

### Approach 1: Classical Machine Learning Benchmark
| Model Name | Test Accuracy | Test Precision | Test Recall | Test F1-Score | Test ROC-AUC | Test PR-AUC | Latency (`benchmark_comparison.json`) |
|---|---|---|---|---|---|---|---|
| **RandomForest** | 99.85% | 100.00% | 97.50% | **98.73%** | 99.996% | **99.94%** | 0.4046 ms |
| **XGBoost** | 99.85% | 97.56% | 100.00% | **98.77%** | 100.00% | **100.00%** | 0.0066 ms (batch) |
| **GradientBoosting**| 99.85% | 97.56% | 100.00% | **98.77%** | 99.92% | **97.44%** | 0.0099 ms (batch) |
| **SVM (RBF Kernel)**| 98.96% | 92.31% | 90.00% | **91.14%** | 99.55% | 92.52% | 0.0784 ms (batch) |
| **LogisticRegression**| 96.44% | 62.50% | 100.00% | 76.92% | 99.50% | 91.86% | 0.0005 ms |
| **DenseMLP (Sklearn)**| 98.67% | 86.05% | 92.50% | **89.16%** | 99.59% | 95.17% | 0.0032 ms (batch) |

### Approach 2: Deep Learning Architectures Benchmark
| Model Architecture | Parameter Count | Best Epoch | Test Accuracy | Test Precision | Test Recall | Test F1-Score | Test ROC-AUC | Test PR-AUC |
|---|---|---|---|---|---|---|---|---|
| **MLP (Baseline)** | 4,033 | 34 | 98.81% | 84.78% | 97.50% | **90.70%** | 99.73% | 95.38% |
| **ResidualMLP** | 18,625 | 42 | 98.37% | 87.18% | 85.00% | **86.08%** | 99.75% | 95.67% |
| **CNN1D** | 15,345 | 41 | 98.81% | 83.33% | 100.00% | **90.91%** | 99.92% | **98.82%** |
| **TabTransformer** | 84,993 | 25 | 98.81% | 83.33% | 100.00% | **90.91%** | 99.93% | **99.03%** |
| **Autoencoder (Anomaly)**| 2,599 | Early Stop (MSE) | 90.37% | 3.70% | 2.50% | **2.99%** | 46.02% | **5.23%** |

> [!IMPORTANT]
> The unsupervised **Autoencoder** demonstrates poor performance (PR-AUC 5.23%, F1 2.99%) when evaluated as an anomaly detector against fraud. This empirical finding is of high research significance: general reconstruction discrepancy does not correlate with targeted financial fraud patterns, highlighting why supervised and cost-sensitive approaches are essential.

---

## 5. Quick-Start Command Matrix

To run the full-stack multi-approach production system, launch the three primary services:

```powershell
# 1. Start Python FastAPI ML Inference Microservice (Port 8000)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir ml-service

# 2. Start Node.js Express API Gateway (Port 3000)
cd backend\node-api
npm run dev

# 3. Start React Frontend Web Application (Port 5173)
cd frontend
npm run dev
```

To run the standalone submission browser laboratory and independent evaluation API:
```powershell
cd submission
.\START_DEMO.ps1
```

For complete instructions, proceed to the specialized guides linked above.

**Evidence:** `README.md`, `PROJECT_PROGRESS.md`, `docs/index.html`, `submission/START_DEMO.ps1`, `Approch-1/webapp/app.py`, `backend/node-api/src/server.ts`, `ml-service/app/main.py`, `Approach-3-Agentic-AI/app/main.py`.
