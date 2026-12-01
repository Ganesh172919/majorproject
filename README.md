# Health Insurance Fraud Intelligence Platform

**Submission verified 1 December 2026:** use the [submission guide](submission/SUBMISSION_GUIDE.md),
[executed audit](submission/SUBMISSION_AUDIT.md), [revised paper](submission/deliverables/IEEE_RESEARCH_PAPER.pdf)
and [documentation prompt](submission/DOCUMENTATION_PROMPT.txt). The revised paper verifies 32 shared
checkpoints and 128 metric rows. The validation-selected intake Random Forest has test F1 0.9873
(39 TP, 0 FP, 1 FN). The historical 29-feature model suite is a separate experiment.
These are retrospective internal workbook results; external state-of-the-art performance is unproven.
Private data and secrets stay local and are excluded from the shareable submission archive.
The supplementary [TabM experiment](submission/results/modern_baseline.json) adds six modern
checkpoints across three fixed training seeds and two regimes. Its seed-ensemble F1 is 0.9639
for intake and 0.9863 for the temporal test; all seed outcomes and paired uncertainty are retained.
The [supplementary audit](submission/deliverables/RESEARCH_AUDIT.md) finds that a
post-hoc depth-two amount/income rule fits all 4,500 observed labels without error.
This is an in-sample shortcut diagnostic, not proof of how labels were generated
or of clinical validity. A separate 25-fold classical experiment reports 425 fits.

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)]()
[![Node](https://img.shields.io/badge/node-18%2B-green.svg)]()
[![React](https://img.shields.io/badge/react-19.0-61dafb.svg)]()
[![License](https://img.shields.io/badge/license-Academic%20Evaluation-orange.svg)](LICENSE)

> **A research portal for human claim review that combines classical ML, PyTorch, Agent K and structured OpenRouter Decisions.**

---

## 1. Executive Summary & Capabilities

Developed for **IIIT Dharwad B.Tech Mini-Project 2 (Data Science & AI, 6th Semester)** under faculty supervision by **Prof. Ramesh Athe** (`ramesh@iiitdwd.ac.in`).

- **Approach 1 (Classical ML & Portal):** 6 classifiers (`XGBoost`, `RandomForest`, `GradientBoosting`, `SVM`, `LogisticRegression`, `DenseMLP`) use a 29-feature contract excluding outcomes and identifiers. Cluster provenance is unverified. Legacy XGBoost replay: **F1 = 0.9877, ROC AUC = 1.0000** at threshold 0.5.
- **Approach 2 (Deep Learning):** Five original PyTorch architectures (`TabTransformer`, `CNN1D`, `ResidualMLP`, `MLP`, `Autoencoder`). Legacy CNN1D and TabTransformer both have F1 0.9091, with AP 0.9882 and 0.9903 respectively. The six new TabM checkpoints are a separate supplementary experiment.
- **Approach 3 (Agentic AI System):** Agent K validates input, executes bounded model/rule/retrieval tools and records provenance. Its legacy scalar score has F1 0.9756; its broader referral policy is evaluated separately. Feature-deviation bars do not automatically constitute SHAP.
- **Approach 4 (Decision Model).** Respan Span-01 Lite and Parallel Decisions Fast supply typed review evidence. Local screening rules provide a recommendation when the cloud is unavailable.

---

## 2. Tested 5-Minute Quickstart

### Local account-only demonstration

See the [local research portal tutorial](docs/tutorials/run-local-portal-demo.md) for setup, a health check, and a synthetic claim walkthrough.

Run `.\submission\START_DEMO.ps1 -Production` and open [the portal](http://127.0.0.1:8001/). Create an account and sign in. The service binds to loopback and disables seeded sign-ins. The four-approach evaluator uses local rules by default.

Open the [Gemini Model Lab](http://127.0.0.1:8001/?workspace=gemini) to compare all eleven checkpoints with Agent K and the Decision Model. The Submission Library previews the IEEE paper, slides, and [IIIT Dharwad Mini Project Report](http://127.0.0.1:8001/?workspace=library&doc=mini-project-report). The demo run results are in `submission/deliverables/IMPROVEMENTS.md`.

Choose **Investigate with Gemini** in the Agent K workspace for demo examples. Gemini 3.5 Flash-Lite summarizes the measured evidence and preserves the local review route. Groq and the local summary are fallbacks. Use [Decision Studio](http://127.0.0.1:8001/?workspace=decision) to compare the two OpenRouter models using quick ML or full investigation evidence.

The Model Lab shows the fitted checkpoint and feature count for each live score. Expand **Workbook holdout results** for the measured comparison. In Decision Studio, select a named model and enable **Try the other cloud model if the selected model fails** to use a second cloud model before local rules.

Run `python Approch-1/scripts/backup_ledger.py --restore-drill` for an online SQLite snapshot and a restore test against a disposable copy. Backups stay in the local `Approch-1/database/backups/` directory.

The evaluation uses the project workbook and synthetic claims. A company pilot needs an independent labelled sample, a human-review workflow, and agreed data handling and access controls before using customer claims.

### Prerequisites
- Python 3.10+ (tested on Python 3.15.0)
- Node.js 18+ (tested on Node.js v24.16.0)

### Quick Launch (PowerShell)

```powershell
# 1. Clone repository and navigate to root
cd c:\Users\RAVIPRAKASH\mini-project

# 2. Launch the research portal on port 8001
.\submission\START_DEMO.ps1
```

```powershell
# For full multi-service development, launch microservices in separate terminals:
# Terminal 1: Python ML Microservice
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000

# Terminal 2: Agentic AI Microservice
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020

# Terminal 3: Node API Gateway
npm --prefix backend/node-api run dev

# Terminal 4: React 19 Frontend Dashboard
npm --prefix frontend run dev
```

Open your browser to:
- **Unified Single-Website Platform (9 Tabs):** [http://127.0.0.1:5173](http://127.0.0.1:5173)
- **Approach 1 Research Portal:** [http://127.0.0.1:8001](http://127.0.0.1:8001)

---

## 3. Architecture at a Glance

```mermaid
flowchart TB
    classDef client fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff;
    classDef gateway fill:#6366f1,stroke:#4338ca,stroke-width:2px,color:#fff;
    classDef compute fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef persistence fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef external fill:#ec4899,stroke:#be185d,stroke-width:2px,color:#fff;

    User([Claims Adjuster / Auditor]):::client -->|HTTPS / Port 5173| Web[React 19 SPA Dashboard\n9 Interactive Views]:::client
    Web -->|REST / JSON| Gateway[Node.js Express BFF Gateway :3000\nCORS Lockdown + Scrypt Auth]:::gateway
    Gateway -->|HTTP Proxy| ML[FastAPI ML Service :8000\nXGBoost + TabTransformer]:::compute
    Gateway -->|HTTP Proxy| Agentic[Agentic Service :8020\n6-Agent Forensic Chain]:::compute
    Gateway -->|Auth Proxy| Hub[Approach 1 Research Hub :8001\nAgent K 7-Tool Consensus]:::compute
    Hub --> DB[(SQLite: claims_decision.db\nclaims_audit + user_accounts)]:::persistence
    Hub --> LLM{{OpenRouter Decisions\nRespan / Parallel / Local rules}}:::external
```

See [Architecture Overview](docs/explanation/architecture/overview.md) for detailed C4 diagrams and [Data Flow](docs/explanation/architecture/data-flow.md) for sequence traces.

---

## 4. Documentation Map by Persona

| Persona | "I want to..." | Recommended Starting Point |
|---|---|---|
| **New Developer** | Set up the entire platform locally in 15 minutes | [Getting Started Tutorial](docs/tutorials/getting-started.md) |
| **Contributor** | Run unit, integration, and browser verification tests | [Run Tests How-To](docs/how-to/develop/run-tests.md) |
| **API Consumer** | Integrate with Express Gateway and ML endpoints | [API Gateway Reference](docs/reference/api/gateway.md) |
| **On-Call Operator** | Troubleshoot an outage or port conflict at 3 a.m. | [Incident Runbooks](docs/runbooks/index.md) |
| **Security Reviewer** | Inspect data flow, trust boundaries, and STRIDE model | [Threat Model (STRIDE)](docs/records/threat-models/system-stride.md) |
| **AI / ML Auditor** | Review model evaluation, feature contracts, and datasheets | [System Card](docs/records/model-cards/system-card.md) |

---

## 5. Technology Stack & Key Results

| Component | Technology | Role | Port | Benchmark Champion |
|---|---|---|---|---|
| Frontend | React 19, Vite, TypeScript | Unified 9-Tab Dashboard | `:5173` | Responsive SPA, Zero Console Errors |
| API Gateway | Node.js, Express, TypeScript | Auth Proxy, BFF, Scrypt Fallback | `:3000` | Sub-5ms Gateway Routing |
| Classical ML | Scikit-learn, XGBoost | Tabular Classifiers & XAI | `:8001` | **XGBoost ($F_1 = 0.9877$, AP $= 1.0$)** |
| Deep Learning | PyTorch 2.0+ | Tabular Neural Networks | `:8000` | **TabTransformer ($F_1 = 0.9091$)** |
| Agentic AI | FastAPI, Pydantic, NetworkX | 7-Tool Consensus & 6-Agent Chain | `:8020` | **Agent K ($F_1 = 0.9756$)** |
| Decision support | OpenRouter Decisions and local rules | Respan Span-01 Lite and Parallel Decisions Fast | `:8001` | Audited local fallback |

---

## 6. Community & Project Governance

- [CONTRIBUTING.md](CONTRIBUTING.md) — How to contribute, branching, and pull request checklist.
- [SECURITY.md](SECURITY.md) — Vulnerability reporting, scope, and AI safety disclosure.
- [SUPPORT.md](SUPPORT.md) — Getting help, FAQ, and academic viva assistance.
- [CHANGELOG.md](CHANGELOG.md) — Version history following Keep a Changelog.
- [Master Documentation Hub](documentation/README.md) & [Production Docs](docs/index.md) — Complete documentation index.

**Evidence:** `submission/START_DEMO.ps1`, `SUBMISSION_VERIFICATION_REPORT.md`, `Approch-1/webapp/app.py`
