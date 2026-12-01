# Master Documentation Hub — Health Insurance Fraud Intelligence Platform

> **Single Consolidated Documentation Root (`documentation/`):**
> **ALL `.md` files across the entire project now reside exclusively inside this single `documentation/` folder.**
> Exactly **zero `.md` files** exist outside `documentation/` (verified across all source trees, submodules, and root directories).
>
> All pre-existing `.md` documents, guides, logs, research notes, and directory `README.md` files have been organized into five specialized sections:
> 1. [`file_reference/`](file_reference/00_FILE_INDEX.md) — 9 Exhaustive Per-File Engineering Reference Manuals
> 2. [`guides/`](guides/01_SYSTEM_ARCHITECTURE.md) — 11 Architectural & Operational Engineering Guides
> 3. [`catalogs/`](catalogs/FILES_ROOT_AND_DOCS.md) — 8 Subsystem File Catalogs
> 4. [`modules/`](modules/root/PROJECT_PROGRESS.md) — Consolidated Historical Module Documentation & Deliverables
> 5. [`readmes/`](readmes/README.md) — All 89 Relocated Directory READMEs Preserving Subsystem Hierarchies

---

## 1. Per-File Engineering Reference Manuals (`documentation/file_reference/`)

Exhaustive, verified, line-level and symbol-level technical specifications covering every file in the project (source code, schemas, mathematical algorithms, routes, configuration parameters, and compiled artifacts):

| Document | Subsystem Scope | File Coverage | Key Architectural Highlights |
|---|---|---:|---|
| [**`00_FILE_INDEX.md`**](file_reference/00_FILE_INDEX.md) | **Master Repository File Index** | All Project Files | Canonical reconciliation table, file mapping, and full crosswalk |
| [**`01_ROOT_AND_DOCS_FILES.md`**](file_reference/01_ROOT_AND_DOCS_FILES.md) | **Root & Docs Reference** | 5 non-`.md` + root docs | Root `.env` (25 keys), `.gitignore` (54 lines), `Health Insurance Fraud Claims.xlsx` (19 cols, 4,500 rows), statement PDF, `docs/index.html` |
| [**`02_APPROACH_1_FILES.md`**](file_reference/02_APPROACH_1_FILES.md) | **Approach 1: Classical ML & Portal** | 355 non-`.md` + 26 docs | 16 `src/` modules, 8 `models/` classes, 34 FastAPI `:8001` routes, 25 automation scripts, SQLite database, IEEE LaTeX paper |
| [**`03_APPROACH_2_FILES.md`**](file_reference/03_APPROACH_2_FILES.md) | **Approach 2: Deep Learning** | 35 non-`.md` + 13 docs | 7 PyTorch scripts, 5 neural checkpoints (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`), 29-feature contract, test metrics |
| [**`04_APPROACH_3_FILES.md`**](file_reference/04_APPROACH_3_FILES.md) | **Approach 3: Standalone Agentic** | 8 non-`.md` + 7 docs | FastAPI `:8020` 6-agent deterministic chain, dual-case Pydantic contract, proportional additive XAI (`BASE=0.05`, `CAP=0.96`), cohort metrics |
| [**`05_BACKEND_FILES.md`**](file_reference/05_BACKEND_FILES.md) | **Backend Gateway: Express** | 25 non-`.md` + 11 docs | Port `:3000` Express TypeScript BFF gateway, cookie-forwarding auth proxy + scrypt fallback store, chat proxy, inference routing |
| [**`06_FRONTEND_FILES.md`**](file_reference/06_FRONTEND_FILES.md) | **Frontend Dashboard: React 19** | 41 non-`.md` + 10 docs | React 19 + TypeScript + Vite `:5173` SPA, 9 feature views, ExecutionLog, Auth context, Agentic dashboard, modular CSS sheets |
| [**`07_ML_SERVICE_FILES.md`**](file_reference/07_ML_SERVICE_FILES.md) | **ML Inference Microservice** | 13 non-`.md` + 5 docs | FastAPI `:8000` inference microservice, `ClaimInput` (`extra="forbid"`), LRU-cached Scikit-learn and PyTorch model services |
| [**`08_SUBMISSION_FILES.md`**](file_reference/08_SUBMISSION_FILES.md) | **Submission Standalone Laboratory** | 414 active + 18 docs | 10 scripts, 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`), pure-JS `engine.mjs` ($\le 4.42 \times 10^{-7}$ parity), deliverables |

---

## 2. System & Architectural Engineering Guides (`documentation/guides/`)

Eleven in-depth architectural manuals, data contracts, and operational runbooks:

1. [**`guides/01_SYSTEM_ARCHITECTURE.md`**](guides/01_SYSTEM_ARCHITECTURE.md) — Multi-portal microservice topology (`:8001`, `:5173`, `:3000`, `:8000`, `:8020`, `:8080`).
2. [**`guides/02_DATASET_AND_FEATURE_ENGINEERING.md`**](guides/02_DATASET_AND_FEATURE_ENGINEERING.md) — Target leakage exclusions (`ClaimStatus`), date expansion, 29/28/27-feature contracts.
3. [**`guides/03_APPROACH_1_CLASSICAL_ML.md`**](guides/03_APPROACH_1_CLASSICAL_ML.md) — Six classical/tabular estimators, XAI waterfall engine, Tier-2 DecisionModel cascade.
4. [**`guides/04_APPROACH_2_DEEP_LEARNING.md`**](guides/04_APPROACH_2_DEEP_LEARNING.md) — Five PyTorch supervised and unsupervised tabular deep learning architectures.
5. [**`guides/05_APPROACH_3_AGENTIC_AI.md`**](guides/05_APPROACH_3_AGENTIC_AI.md) — 6-agent deterministic rule chain vs Approach 1 7-tool Agent K orchestrator.
6. [**`guides/06_BACKEND_GATEWAY_NODE_API.md`**](guides/06_BACKEND_GATEWAY_NODE_API.md) — Express TypeScript API gateway and fallback resilience mechanisms.
7. [**`guides/07_FRONTEND_WEB_DASHBOARD.md`**](guides/07_FRONTEND_WEB_DASHBOARD.md) — React TypeScript SPA component hierarchy and responsive design system.
8. [**`guides/08_ML_INFERENCE_MICROSERVICE.md`**](guides/08_ML_INFERENCE_MICROSERVICE.md) — FastAPI high-throughput ML/DL inference microservice (`:8000`).
9. [**`guides/09_SUBMISSION_STANDALONE_LABORATORY.md`**](guides/09_SUBMISSION_STANDALONE_LABORATORY.md) — 4-regime evaluation and zero-dependency browser JavaScript laboratory.
10. [**`guides/10_FILE_BY_FILE_CATALOG.md`**](guides/10_FILE_BY_FILE_CATALOG.md) — Master file-by-file technical encyclopedia.
11. [**`guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`**](guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md) — Local startup, verification test suites, logging, and incident troubleshooting.

---

## 3. Subsystem File Catalogs (`documentation/catalogs/`)

- [**`FILES_ROOT_AND_DOCS.md`**](catalogs/FILES_ROOT_AND_DOCS.md) — Root configuration, raw data workbook, statement PDF, and HTML docs viewer.
- [**`FILES_APPROACH_1.md`**](catalogs/FILES_APPROACH_1.md) — Classical ML modules, estimators, webapp routes, scripts, and database schema.
- [**`FILES_APPROACH_2.md`**](catalogs/FILES_APPROACH_2.md) — PyTorch deep learning scripts, models, checkpoints, and processed tensors.
- [**`FILES_APPROACH_3.md`**](catalogs/FILES_APPROACH_3.md) — Standalone agentic microservice, clinical rules, and cohort evaluations.
- [**`FILES_BACKEND.md`**](catalogs/FILES_BACKEND.md) — Express gateway, authentication proxy, and fallback store.
- [**`FILES_FRONTEND.md`**](catalogs/FILES_FRONTEND.md) — React SPA pages, components, hooks, and stylesheets.
- [**`FILES_ML_SERVICE.md`**](catalogs/FILES_ML_SERVICE.md) — FastAPI inference microservice, schemas, and prediction services.
- [**`FILES_SUBMISSION.md`**](catalogs/FILES_SUBMISSION.md) — Standalone submission package, client-side engine, and deliverables.

---

## 4. Relocated Directory READMEs (`documentation/readmes/`)

All 89 pre-existing directory `README.md` files have been moved into `documentation/readmes/` while strictly preserving their relative subdirectory paths:
- [**`readmes/README.md`**](readmes/README.md) (relocated repository root README)
- [**`readmes/docs/README.md`**](readmes/docs/README.md) (relocated `docs/README.md`)
- [**`readmes/Approach-3-Agentic-AI/`**](readmes/Approach-3-Agentic-AI/README.md) (7 README files across root, app, api, services, docs, documentation, evaluation)
- [**`readmes/Approch-1/`**](readmes/Approch-1/README.md) (24 README files across root, data, database, docs, evaluation, logs, models, notebooks, paper, scripts, src, webapp)
- [**`readmes/Approch-2-DL/`**](readmes/Approch-2-DL/README.md) (13 README files across root, documentation, evaluation, logs, models, results, scripts)
- [**`readmes/backend/`**](readmes/backend/README.md) (11 README files across root, node-api, shared, src, controllers, middleware, routes, schemas, services)
- [**`readmes/frontend/`**](readmes/frontend/README.md) (10 README files across root, src, agentic, components, lib, pages, styles)
- [**`readmes/ml-service/`**](readmes/ml-service/README.md) (5 README files across root, app, api, schemas, services)
- [**`readmes/submission/`**](readmes/submission/README.md) (17 README files across root, data, deliverables, figures, models, results, scripts, website)

---

## 5. Relocated Historical Module Documentation (`documentation/modules/`)

- [**`modules/root/PROJECT_PROGRESS.md`**](modules/root/PROJECT_PROGRESS.md) — Project milestones and chronological progress ledger.
- [**`modules/Approch-1/KEY_RESULTS.md`**](modules/Approch-1/KEY_RESULTS.md) & [**`results.md`**](modules/Approch-1/results.md) — Benchmark summaries.
- [**`modules/Approch-1/docs/`**](modules/Approch-1/docs/01_project_overview.md) — 7 historical introductory guides (`01_project_overview.md` to `07_detailed_learning_notes.md`).
- [**`modules/Approch-1/documentation/`**](modules/Approch-1/documentation/01_project_overview.md) — 8 technical guides, project logbook, viva voce preparation guide, and research progress report.
- [**`modules/Approch-1/evaluation/result_analysis.md`**](modules/Approch-1/evaluation/result_analysis.md) — Empirical evaluation breakdown.
- [**`modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md`**](modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md) — Markdown transcription of research paper.
- [**`modules/submission/deliverables/PROJECT_LOGBOOK.md`**](modules/submission/deliverables/PROJECT_LOGBOOK.md) & [**`VIVA_VOCE_PREPARATION_GUIDE.md`**](modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md) — Submission deliverables.

---

## 6. Non-Markdown Documentation Assets Outside `documentation/`

The following non-markdown documentation viewers and binary reports remain in place:
- **Searchable Static HTML Hub:** [`docs/index.html`](../docs/index.html)
- **Interactive SVG Architecture Studio:** [`Approch-1/docs/archify/interactive.html`](../Approch-1/docs/archify/interactive.html)
- **Legacy HTML Snapshot:** [`Approch-1/docs/full_documentation.html`](../Approch-1/docs/full_documentation.html)
- **Compiled PDF / DOCX / PPTX Deliverables:**
  - [`Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf`](../Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf)
  - [`Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf`](../Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf)
  - [`Approch-1/paper/IEEE_RESEARCH_PAPER.pdf`](../Approch-1/paper/IEEE_RESEARCH_PAPER.pdf)
  - [`submission/deliverables/`](../submission/deliverables/) (`PROJECT_REPORT.pdf`, `Project_Report.docx`, `IEEE_RESEARCH_PAPER.pdf`, `Research_Paper.docx`, `TECHNICAL_REPORT.pdf`, `Presentation.pptx`, `Submission_Package.zip`)


---

## 7. Production Documentation Suite (`docs/` & Root Community Files)

> **Enhanced (Verified 2026-11-11):**  
> A complete, production-grade technical documentation suite structured under the **Diátaxis framework** is now available in [`docs/`](../docs/index.md):
> - **Front Door Portal:** [`docs/index.md`](../docs/index.md) (Persona navigation, C4 architecture, and quadrant map)
> - **Getting Started Tutorial:** [`docs/tutorials/getting-started.md`](../docs/tutorials/getting-started.md) (Local setup in <= 15 minutes)
> - **Technical Configuration Reference:** [`docs/reference/configuration.md`](../docs/reference/configuration.md) (39 environment variables cataloged)
> - **Security Threat Models:** [`docs/records/threat-models/system-stride.md`](../docs/records/threat-models/system-stride.md) (STRIDE & OWASP GenAI Top 10)
> - **Architecture Decision Records:** [`docs/records/decisions/0000-use-madr.md`](../docs/records/decisions/0000-use-madr.md) (ADR-0000 through ADR-0006)
> - **Incident Runbooks:** [`docs/runbooks/index.md`](../docs/runbooks/index.md) (Step-by-step operator guides)
> - **LLM Index:** [`llms.txt`](../llms.txt) (Machine-readable navigation index)
