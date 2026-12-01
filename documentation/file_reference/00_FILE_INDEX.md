# 00 · Master Workspace File Index & Consolidated Documentation Map

> **Canonical Inventory:** Complete audited listing of every file in `c:\Users\RAVIPRAKASH\mini-project` (excluding dependency/VCS/cache directories `.git/`, `.venv/`, `.submission-venv/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`).
>
> **Consolidation Policy — Single Documentation Folder (`documentation/`):**
> **ALL 143 `.md` files across the entire project now reside exclusively inside `documentation/`.**
> Exactly **zero `.md` files** exist outside `documentation/`. All 89 directory `README.md` files (including the repository root `README.md` and `docs/README.md`) have been moved into `documentation/readmes/`, joined by 25 historical module docs in `documentation/modules/`, 11 guides in `documentation/guides/`, 8 catalogs in `documentation/catalogs/`, 9 file reference manuals in `documentation/file_reference/`, and the master index [`documentation/README.md`](../README.md).

## 1. Repository File Count Reconciliation

| Subsystem / Category | Deep Reference Manual | Non-`.md` Files | Relocated Directory `README.md` | Relocated Non-README `.md` | Documentation Infrastructure | Total Covered |
|---|---|---:|---:|---:|---:|---:|
| Root & Master HTML Portal | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) | 5 | 2 (`readmes/README.md`, `readmes/docs/README.md`) | 20 (`1` root + `11` guides + `8` catalogs) | 10 (`README.md` + `00`–`08`) | 37 |
| Approach 1 (`Approch-1/`) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) | 355 | 24 | 22 | — | 401 |
| Approach 2 DL (`Approch-2-DL/`) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) | 35 | 13 | 0 | — | 48 |
| Approach 3 Agentic (`Approach-3-Agentic-AI/`) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) | 8 | 7 | 0 | — | 15 |
| Backend Gateway (`backend/node-api/`) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) | 25 | 11 | 0 | — | 36 |
| Frontend SPA (`frontend/`) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) | 41 | 10 | 0 | — | 51 |
| ML Microservice (`ml-service/`) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) | 13 | 5 | 0 | — | 18 |
| Standalone Submission (`submission/`) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) | 414 (`170` active + `244` `.build/`) | 17 (`16` active + `1` `.build/`) | 2 | — | 433 |
| **Total Workspace** | **[documentation/README.md](../README.md)** | **896** | **89** | **44** | **10** | **1,039** |

> **Historical File Status Note:** Earlier documentation tables referenced `DECISIONS.md` and `Mini_Project_2_Full_Low_Level_Technical_Specification.docx` at the repository root. On disk in this workspace, `DECISIONS.md` is absent and `Mini_Project_2_Full_Low_Level_Technical_Specification.docx` is recorded as deleted (`D`) in git status.

---

## 2A. Consolidated Non-`README.md` Markdown Files (`44` Moved Files)

Every pre-existing non-`README.md` file was relocated into `documentation/guides/`, `documentation/catalogs/`, or `documentation/modules/`:

| # | Original Workspace Path | New Unified Path under `documentation/` | Size (B) | Lines |
|---:|---|---|---:|---:|
| 1 | `docs/FILES_APPROACH_1.md` | [`documentation/catalogs/FILES_APPROACH_1.md`](../catalogs/FILES_APPROACH_1.md) | 46,476 | 359 |
| 2 | `docs/FILES_APPROACH_2.md` | [`documentation/catalogs/FILES_APPROACH_2.md`](../catalogs/FILES_APPROACH_2.md) | 12,603 | 113 |
| 3 | `docs/FILES_APPROACH_3.md` | [`documentation/catalogs/FILES_APPROACH_3.md`](../catalogs/FILES_APPROACH_3.md) | 9,813 | 82 |
| 4 | `docs/FILES_BACKEND.md` | [`documentation/catalogs/FILES_BACKEND.md`](../catalogs/FILES_BACKEND.md) | 12,196 | 99 |
| 5 | `docs/FILES_FRONTEND.md` | [`documentation/catalogs/FILES_FRONTEND.md`](../catalogs/FILES_FRONTEND.md) | 19,570 | 157 |
| 6 | `docs/FILES_ML_SERVICE.md` | [`documentation/catalogs/FILES_ML_SERVICE.md`](../catalogs/FILES_ML_SERVICE.md) | 8,802 | 93 |
| 7 | `docs/FILES_ROOT_AND_DOCS.md` | [`documentation/catalogs/FILES_ROOT_AND_DOCS.md`](../catalogs/FILES_ROOT_AND_DOCS.md) | 17,721 | 97 |
| 8 | `docs/FILES_SUBMISSION.md` | [`documentation/catalogs/FILES_SUBMISSION.md`](../catalogs/FILES_SUBMISSION.md) | 22,929 | 137 |
| 9 | `docs/01_SYSTEM_ARCHITECTURE.md` | [`documentation/guides/01_SYSTEM_ARCHITECTURE.md`](../guides/01_SYSTEM_ARCHITECTURE.md) | 17,743 | 199 |
| 10 | `docs/02_DATASET_AND_FEATURE_ENGINEERING.md` | [`documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md`](../guides/02_DATASET_AND_FEATURE_ENGINEERING.md) | 12,310 | 163 |
| 11 | `docs/03_APPROACH_1_CLASSICAL_ML.md` | [`documentation/guides/03_APPROACH_1_CLASSICAL_ML.md`](../guides/03_APPROACH_1_CLASSICAL_ML.md) | 17,643 | 221 |
| 12 | `docs/04_APPROACH_2_DEEP_LEARNING.md` | [`documentation/guides/04_APPROACH_2_DEEP_LEARNING.md`](../guides/04_APPROACH_2_DEEP_LEARNING.md) | 12,162 | 169 |
| 13 | `docs/05_APPROACH_3_AGENTIC_AI.md` | [`documentation/guides/05_APPROACH_3_AGENTIC_AI.md`](../guides/05_APPROACH_3_AGENTIC_AI.md) | 15,622 | 191 |
| 14 | `docs/06_BACKEND_GATEWAY_NODE_API.md` | [`documentation/guides/06_BACKEND_GATEWAY_NODE_API.md`](../guides/06_BACKEND_GATEWAY_NODE_API.md) | 12,073 | 196 |
| 15 | `docs/07_FRONTEND_WEB_DASHBOARD.md` | [`documentation/guides/07_FRONTEND_WEB_DASHBOARD.md`](../guides/07_FRONTEND_WEB_DASHBOARD.md) | 12,651 | 171 |
| 16 | `docs/08_ML_INFERENCE_MICROSERVICE.md` | [`documentation/guides/08_ML_INFERENCE_MICROSERVICE.md`](../guides/08_ML_INFERENCE_MICROSERVICE.md) | 9,624 | 194 |
| 17 | `docs/09_SUBMISSION_STANDALONE_LABORATORY.md` | [`documentation/guides/09_SUBMISSION_STANDALONE_LABORATORY.md`](../guides/09_SUBMISSION_STANDALONE_LABORATORY.md) | 9,000 | 148 |
| 18 | `docs/10_FILE_BY_FILE_CATALOG.md` | [`documentation/guides/10_FILE_BY_FILE_CATALOG.md`](../guides/10_FILE_BY_FILE_CATALOG.md) | 41,009 | 309 |
| 19 | `docs/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md` | [`documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`](../guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md) | 20,757 | 290 |
| 20 | `Approch-1/KEY_RESULTS.md` | [`documentation/modules/Approch-1/KEY_RESULTS.md`](../modules/Approch-1/KEY_RESULTS.md) | 2,659 | 28 |
| 21 | `Approch-1/docs/01_project_overview.md` | [`documentation/modules/Approch-1/docs/01_project_overview.md`](../modules/Approch-1/docs/01_project_overview.md) | 609 | 11 |
| 22 | `Approch-1/docs/02_dataset_analysis.md` | [`documentation/modules/Approch-1/docs/02_dataset_analysis.md`](../modules/Approch-1/docs/02_dataset_analysis.md) | 626 | 11 |
| 23 | `Approch-1/docs/03_eda.md` | [`documentation/modules/Approch-1/docs/03_eda.md`](../modules/Approch-1/docs/03_eda.md) | 608 | 11 |
| 24 | `Approch-1/docs/04_methodology.md` | [`documentation/modules/Approch-1/docs/04_methodology.md`](../modules/Approch-1/docs/04_methodology.md) | 604 | 11 |
| 25 | `Approch-1/docs/05_results.md` | [`documentation/modules/Approch-1/docs/05_results.md`](../modules/Approch-1/docs/05_results.md) | 572 | 11 |
| 26 | `Approch-1/docs/06_website_usage.md` | [`documentation/modules/Approch-1/docs/06_website_usage.md`](../modules/Approch-1/docs/06_website_usage.md) | 1,155 | 13 |
| 27 | `Approch-1/docs/07_detailed_learning_notes.md` | [`documentation/modules/Approch-1/docs/07_detailed_learning_notes.md`](../modules/Approch-1/docs/07_detailed_learning_notes.md) | 620 | 11 |
| 28 | `Approch-1/documentation/01_project_overview.md` | [`documentation/modules/Approch-1/documentation/01_project_overview.md`](../modules/Approch-1/documentation/01_project_overview.md) | 8,598 | 148 |
| 29 | `Approch-1/documentation/02_dataset_analysis.md` | [`documentation/modules/Approch-1/documentation/02_dataset_analysis.md`](../modules/Approch-1/documentation/02_dataset_analysis.md) | 4,983 | 89 |
| 30 | `Approch-1/documentation/03_eda.md` | [`documentation/modules/Approch-1/documentation/03_eda.md`](../modules/Approch-1/documentation/03_eda.md) | 3,750 | 50 |
| 31 | `Approch-1/documentation/04_methodology.md` | [`documentation/modules/Approch-1/documentation/04_methodology.md`](../modules/Approch-1/documentation/04_methodology.md) | 5,611 | 68 |
| 32 | `Approch-1/documentation/05_results.md` | [`documentation/modules/Approch-1/documentation/05_results.md`](../modules/Approch-1/documentation/05_results.md) | 12,760 | 171 |
| 33 | `Approch-1/documentation/06_setup_and_usage.md` | [`documentation/modules/Approch-1/documentation/06_setup_and_usage.md`](../modules/Approch-1/documentation/06_setup_and_usage.md) | 9,302 | 141 |
| 34 | `Approch-1/documentation/07_learning_notes.md` | [`documentation/modules/Approch-1/documentation/07_learning_notes.md`](../modules/Approch-1/documentation/07_learning_notes.md) | 6,196 | 56 |
| 35 | `Approch-1/documentation/08_decision_model_and_xai.md` | [`documentation/modules/Approch-1/documentation/08_decision_model_and_xai.md`](../modules/Approch-1/documentation/08_decision_model_and_xai.md) | 11,392 | 211 |
| 36 | `Approch-1/documentation/PROJECT_LOGBOOK.md` | [`documentation/modules/Approch-1/documentation/PROJECT_LOGBOOK.md`](../modules/Approch-1/documentation/PROJECT_LOGBOOK.md) | 1,938 | 29 |
| 37 | `Approch-1/documentation/RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md` | [`documentation/modules/Approch-1/documentation/RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md`](../modules/Approch-1/documentation/RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md) | 24,004 | 269 |
| 38 | `Approch-1/documentation/VIVA_VOCE_PREPARATION_GUIDE.md` | [`documentation/modules/Approch-1/documentation/VIVA_VOCE_PREPARATION_GUIDE.md`](../modules/Approch-1/documentation/VIVA_VOCE_PREPARATION_GUIDE.md) | 10,260 | 186 |
| 39 | `Approch-1/evaluation/result_analysis.md` | [`documentation/modules/Approch-1/evaluation/result_analysis.md`](../modules/Approch-1/evaluation/result_analysis.md) | 2,346 | 24 |
| 40 | `Approch-1/paper/IEEE_RESEARCH_PAPER.md` | [`documentation/modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md`](../modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md) | 37,104 | 458 |
| 41 | `Approch-1/results.md` | [`documentation/modules/Approch-1/results.md`](../modules/Approch-1/results.md) | 2,659 | 28 |
| 42 | `PROJECT_PROGRESS.md` | [`documentation/modules/root/PROJECT_PROGRESS.md`](../modules/root/PROJECT_PROGRESS.md) | 20,154 | 234 |
| 43 | `submission/deliverables/PROJECT_LOGBOOK.md` | [`documentation/modules/submission/deliverables/PROJECT_LOGBOOK.md`](../modules/submission/deliverables/PROJECT_LOGBOOK.md) | 1,938 | 29 |
| 44 | `submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md` | [`documentation/modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md`](../modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md) | 10,260 | 186 |

### Newly Created Unified Documentation Files (`10` Files)

| # | Workspace Path | Role |
|---:|---|---|
| 1 | [`documentation/README.md`](../README.md) | Unified Documentation Hub linking guides, catalogs, in-place READMEs, and per-file engineering manuals |
| 2 | [`documentation/file_reference/00_FILE_INDEX.md`](00_FILE_INDEX.md) | Master 1,038-file inventory, moved non-README crosswalk, and in-place README registry (this file) |
| 3 | [`documentation/file_reference/01_ROOT_AND_DOCS_FILES.md`](01_ROOT_AND_DOCS_FILES.md) | Detailed per-file engineering reference for root configs, workbook schema, project PDF, and `docs/index.html` |
| 4 | [`documentation/file_reference/02_APPROACH_1_FILES.md`](02_APPROACH_1_FILES.md) | Exhaustive module-by-module manual for `Approch-1/` (src, models, scripts, webapp, paper, notebooks, DB, eval) |
| 5 | [`documentation/file_reference/03_APPROACH_2_FILES.md`](03_APPROACH_2_FILES.md) | Detailed reference for `Approch-2-DL/` PyTorch models, checkpoints, training scripts, and evaluation plots |
| 6 | [`documentation/file_reference/04_APPROACH_3_FILES.md`](04_APPROACH_3_FILES.md) | Detailed reference for `Approach-3-Agentic-AI/` FastAPI 6-agent service, rulebook XAI, and cohort metrics |
| 7 | [`documentation/file_reference/05_BACKEND_FILES.md`](05_BACKEND_FILES.md) | Detailed reference for `backend/node-api/` Express gateway (`src/` + compiled `dist/` + schemas) |
| 8 | [`documentation/file_reference/06_FRONTEND_FILES.md`](06_FRONTEND_FILES.md) | Detailed reference for `frontend/` React 19 + TypeScript SPA, components, pages, hooks, and CSS stylesheets |
| 9 | [`documentation/file_reference/07_ML_SERVICE_FILES.md`](07_ML_SERVICE_FILES.md) | Detailed reference for `ml-service/` FastAPI ML/DL inference server and LRU model loaders |
| 10 | [`documentation/file_reference/08_SUBMISSION_FILES.md`](08_SUBMISSION_FILES.md) | Detailed reference for `submission/` scripts, 4-regime contracts/models, pure-JS website, deliverables, and `.build/` |

---

## 2B. In-Place Directory `README.md` Files (`88` Files)

All **88** pre-existing directory `README.md` files stay in their original locations (`./README.md`, `docs/README.md`, and module/subdirectory `README.md`s):

| # | Workspace Path | Size (B) | Lines |
|---:|---|---:|---:|
| 1 | [`Approach-3-Agentic-AI/README.md`](../../Approach-3-Agentic-AI/README.md) | 9,461 | 90 |
| 2 | [`Approach-3-Agentic-AI/app/README.md`](../../Approach-3-Agentic-AI/app/README.md) | 4,075 | 28 |
| 3 | [`Approach-3-Agentic-AI/app/api/README.md`](../../Approach-3-Agentic-AI/app/api/README.md) | 1,875 | 10 |
| 4 | [`Approach-3-Agentic-AI/app/services/README.md`](../../Approach-3-Agentic-AI/app/services/README.md) | 1,211 | 11 |
| 5 | [`Approach-3-Agentic-AI/docs/README.md`](../../Approach-3-Agentic-AI/docs/README.md) | 8,571 | 110 |
| 6 | [`Approach-3-Agentic-AI/documentation/README.md`](../../Approach-3-Agentic-AI/documentation/README.md) | 5,672 | 45 |
| 7 | [`Approach-3-Agentic-AI/evaluation/README.md`](../../Approach-3-Agentic-AI/evaluation/README.md) | 2,216 | 34 |
| 8 | [`Approch-1/README.md`](../../Approch-1/README.md) | 20,535 | 198 |
| 9 | [`Approch-1/data/README.md`](../../Approch-1/data/README.md) | 1,307 | 22 |
| 10 | [`Approch-1/data/processed/README.md`](../../Approch-1/data/processed/README.md) | 1,225 | 16 |
| 11 | [`Approch-1/data/raw/README.md`](../../Approch-1/data/raw/README.md) | 855 | 10 |
| 12 | [`Approch-1/database/README.md`](../../Approch-1/database/README.md) | 2,725 | 64 |
| 13 | [`Approch-1/database/benchmark_bills/README.md`](../../Approch-1/database/benchmark_bills/README.md) | 2,774 | 25 |
| 14 | [`Approch-1/database/dossiers/README.md`](../../Approch-1/database/dossiers/README.md) | 744 | 8 |
| 15 | [`Approch-1/docs/README.md`](../../Approch-1/docs/README.md) | 1,023 | 8 |
| 16 | [`Approch-1/docs/archify/README.md`](../../Approch-1/docs/archify/README.md) | 469 | 5 |
| 17 | [`Approch-1/docs/images/README.md`](../../Approch-1/docs/images/README.md) | 859 | 11 |
| 18 | [`Approch-1/documentation/README.md`](../../Approch-1/documentation/README.md) | 7,062 | 51 |
| 19 | [`Approch-1/evaluation/README.md`](../../Approch-1/evaluation/README.md) | 4,651 | 36 |
| 20 | [`Approch-1/evaluation/eda_plots/README.md`](../../Approch-1/evaluation/eda_plots/README.md) | 1,652 | 20 |
| 21 | [`Approch-1/logs/README.md`](../../Approch-1/logs/README.md) | 1,355 | 16 |
| 22 | [`Approch-1/models/README.md`](../../Approch-1/models/README.md) | 1,369 | 27 |
| 23 | [`Approch-1/notebooks/README.md`](../../Approch-1/notebooks/README.md) | 1,641 | 24 |
| 24 | [`Approch-1/paper/README.md`](../../Approch-1/paper/README.md) | 1,752 | 16 |
| 25 | [`Approch-1/paper/figures/README.md`](../../Approch-1/paper/figures/README.md) | 1,551 | 17 |
| 26 | [`Approch-1/scripts/README.md`](../../Approch-1/scripts/README.md) | 5,775 | 36 |
| 27 | [`Approch-1/src/README.md`](../../Approch-1/src/README.md) | 7,544 | 39 |
| 28 | [`Approch-1/src/models/README.md`](../../Approch-1/src/models/README.md) | 3,396 | 60 |
| 29 | [`Approch-1/webapp/README.md`](../../Approch-1/webapp/README.md) | 10,797 | 139 |
| 30 | [`Approch-1/webapp/static/README.md`](../../Approch-1/webapp/static/README.md) | 909 | 13 |
| 31 | [`Approch-1/webapp/templates/README.md`](../../Approch-1/webapp/templates/README.md) | 1,658 | 12 |
| 32 | [`Approch-2-DL/README.md`](../../Approch-2-DL/README.md) | 12,865 | 268 |
| 33 | [`Approch-2-DL/documentation/README.md`](../../Approch-2-DL/documentation/README.md) | 5,241 | 52 |
| 34 | [`Approch-2-DL/evaluation/README.md`](../../Approch-2-DL/evaluation/README.md) | 1,197 | 17 |
| 35 | [`Approch-2-DL/logs/README.md`](../../Approch-2-DL/logs/README.md) | 1,029 | 16 |
| 36 | [`Approch-2-DL/models/README.md`](../../Approch-2-DL/models/README.md) | 1,068 | 17 |
| 37 | [`Approch-2-DL/models/autoencoder/README.md`](../../Approch-2-DL/models/autoencoder/README.md) | 960 | 9 |
| 38 | [`Approch-2-DL/models/cnn1d/README.md`](../../Approch-2-DL/models/cnn1d/README.md) | 824 | 9 |
| 39 | [`Approch-2-DL/models/mlp/README.md`](../../Approch-2-DL/models/mlp/README.md) | 654 | 9 |
| 40 | [`Approch-2-DL/models/residualmlp/README.md`](../../Approch-2-DL/models/residualmlp/README.md) | 753 | 9 |
| 41 | [`Approch-2-DL/models/tabtransformer/README.md`](../../Approch-2-DL/models/tabtransformer/README.md) | 910 | 9 |
| 42 | [`Approch-2-DL/results/README.md`](../../Approch-2-DL/results/README.md) | 1,942 | 24 |
| 43 | [`Approch-2-DL/results/processed/README.md`](../../Approch-2-DL/results/processed/README.md) | 1,085 | 14 |
| 44 | [`Approch-2-DL/scripts/README.md`](../../Approch-2-DL/scripts/README.md) | 4,208 | 42 |
| 45 | [`README.md`](../../README.md) | 13,545 | 220 |
| 46 | [`backend/README.md`](../../backend/README.md) | 1,513 | 29 |
| 47 | [`backend/node-api/README.md`](../../backend/node-api/README.md) | 11,293 | 170 |
| 48 | [`backend/node-api/shared/README.md`](../../backend/node-api/shared/README.md) | 334 | 5 |
| 49 | [`backend/node-api/src/README.md`](../../backend/node-api/src/README.md) | 3,114 | 22 |
| 50 | [`backend/node-api/src/agentic/README.md`](../../backend/node-api/src/agentic/README.md) | 1,587 | 14 |
| 51 | [`backend/node-api/src/controllers/README.md`](../../backend/node-api/src/controllers/README.md) | 284 | 3 |
| 52 | [`backend/node-api/src/middleware/README.md`](../../backend/node-api/src/middleware/README.md) | 293 | 3 |
| 53 | [`backend/node-api/src/routes/README.md`](../../backend/node-api/src/routes/README.md) | 3,115 | 22 |
| 54 | [`backend/node-api/src/schemas/README.md`](../../backend/node-api/src/schemas/README.md) | 258 | 3 |
| 55 | [`backend/node-api/src/services/README.md`](../../backend/node-api/src/services/README.md) | 368 | 3 |
| 56 | [`backend/node-api/src/shared/README.md`](../../backend/node-api/src/shared/README.md) | 564 | 7 |
| 57 | [`docs/README.md`](../../docs/README.md) | 17,693 | 167 |
| 58 | [`frontend/README.md`](../../frontend/README.md) | 15,836 | 167 |
| 59 | [`frontend/src/README.md`](../../frontend/src/README.md) | 4,622 | 67 |
| 60 | [`frontend/src/agentic/README.md`](../../frontend/src/agentic/README.md) | 3,187 | 53 |
| 61 | [`frontend/src/agentic/components/README.md`](../../frontend/src/agentic/components/README.md) | 2,356 | 17 |
| 62 | [`frontend/src/agentic/data/README.md`](../../frontend/src/agentic/data/README.md) | 600 | 7 |
| 63 | [`frontend/src/agentic/pages/README.md`](../../frontend/src/agentic/pages/README.md) | 1,096 | 12 |
| 64 | [`frontend/src/components/README.md`](../../frontend/src/components/README.md) | 2,775 | 41 |
| 65 | [`frontend/src/lib/README.md`](../../frontend/src/lib/README.md) | 2,504 | 41 |
| 66 | [`frontend/src/pages/README.md`](../../frontend/src/pages/README.md) | 5,704 | 54 |
| 67 | [`frontend/src/styles/README.md`](../../frontend/src/styles/README.md) | 2,903 | 54 |
| 68 | [`ml-service/README.md`](../../ml-service/README.md) | 9,804 | 154 |
| 69 | [`ml-service/app/README.md`](../../ml-service/app/README.md) | 1,686 | 30 |
| 70 | [`ml-service/app/api/README.md`](../../ml-service/app/api/README.md) | 1,823 | 25 |
| 71 | [`ml-service/app/schemas/README.md`](../../ml-service/app/schemas/README.md) | 2,283 | 37 |
| 72 | [`ml-service/app/services/README.md`](../../ml-service/app/services/README.md) | 2,894 | 32 |
| 73 | [`submission/.build/portable-test/submission/README.md`](../../submission/.build/portable-test/submission/README.md) | 7,176 | 120 |
| 74 | [`submission/README.md`](../../submission/README.md) | 20,470 | 282 |
| 75 | [`submission/data/README.md`](../../submission/data/README.md) | 1,380 | 20 |
| 76 | [`submission/deliverables/README.md`](../../submission/deliverables/README.md) | 1,327 | 16 |
| 77 | [`submission/figures/README.md`](../../submission/figures/README.md) | 3,838 | 33 |
| 78 | [`submission/models/README.md`](../../submission/models/README.md) | 1,115 | 18 |
| 79 | [`submission/models/baseline/README.md`](../../submission/models/baseline/README.md) | 1,407 | 24 |
| 80 | [`submission/models/intake/README.md`](../../submission/models/intake/README.md) | 1,075 | 24 |
| 81 | [`submission/models/no_amount/README.md`](../../submission/models/no_amount/README.md) | 953 | 22 |
| 82 | [`submission/models/temporal/README.md`](../../submission/models/temporal/README.md) | 1,051 | 22 |
| 83 | [`submission/results/README.md`](../../submission/results/README.md) | 2,423 | 32 |
| 84 | [`submission/scripts/README.md`](../../submission/scripts/README.md) | 4,416 | 32 |
| 85 | [`submission/website/.openai/README.md`](../../submission/website/.openai/README.md) | 492 | 7 |
| 86 | [`submission/website/README.md`](../../submission/website/README.md) | 7,869 | 127 |
| 87 | [`submission/website/dist/README.md`](../../submission/website/dist/README.md) | 2,152 | 17 |
| 88 | [`submission/website/dist/models/README.md`](../../submission/website/dist/models/README.md) | 1,762 | 24 |

---

## 3. Complete Non-Markdown Workspace File Registry (`896` Files)

### Root & Docs — `5` files → [`01_ROOT_AND_DOCS_FILES.md`](01_ROOT_AND_DOCS_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `.env` | 3,832 | `env` (25 variable names; values redacted) | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) |
| `.gitignore` | 611 | `.gitignore` | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) |
| `Health Insurance Fraud Claims.xlsx` | 886,099 | `xlsx` | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) |
| `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf` | 6,672 | `pdf` | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) |
| `docs/index.html` | 31,083 | `html` (544L) | [01_ROOT_AND_DOCS_FILES.md](01_ROOT_AND_DOCS_FILES.md) |

### Approach 1 — Classical ML, Webapp & Paper (`Approch-1/`) — `355` files → [`02_APPROACH_1_FILES.md`](02_APPROACH_1_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `Approch-1/.env` | 3,832 | `env` (25 variable names; values redacted) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/.env.example` | 1,345 | `env` (21 variable names; values redacted) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/.gitignore` | 266 | `.gitignore` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/requirements.txt` | 1,036 | `log/txt` (26L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_test.csv` | 53,930 | `csv` (675 rows x 13 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_test.npy` | 156,728 | `npy` (shape=[675, 29], float64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_train.csv` | 250,491 | `csv` (3150 rows x 13 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_train.npy` | 730,928 | `npy` (shape=[3150, 29], float64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_val.csv` | 53,928 | `csv` (675 rows x 13 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/X_val.npy` | 156,728 | `npy` (shape=[675, 29], float64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/feature_names.txt` | 703 | `log/txt` (29L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/preprocessor.joblib` | 4,297 | `joblib` (ColumnTransformer, 20 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_test.csv` | 2,033 | `csv` (675 rows x 1 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_test.npy` | 5,528 | `npy` (shape=[675], int64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_train.csv` | 9,458 | `csv` (3150 rows x 1 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_train.npy` | 25,328 | `npy` (shape=[3150], int64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_val.csv` | 2,033 | `csv` (675 rows x 1 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/processed/y_val.npy` | 5,528 | `npy` (shape=[675], int64) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/data/raw/Health Insurance Fraud Claims.xlsx` | 886,099 | `xlsx` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/database/claims_decision.db` | 3,309,568 | `sqlite` (6 tables) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/database/dossiers/DOSSIER_BENCH-ae8c5dbc-5760-420f-9ebf-0a1de17526e3.pdf` | 4,934 | `pdf` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/full_documentation.html` | 22,724 | `html` (267L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/archify/interactive.html` | 28,418 | `html` (460L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/images/architecture_approach1.png` | 900,821 | `png` (1408x768 RGB) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/images/architecture_data_flow.png` | 1,461,889 | `png` (1408x768 RGB) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/images/architecture_deployment.png` | 1,214,098 | `png` (1408x768 RGB) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/images/architecture_unified.png` | 746,403 | `png` (1408x768 RGB) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/docs/images/explainable_reasoning_layer.png` | 1,178,153 | `png` (1408x768 RGB) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf` | 584,392 | `pdf` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/auth_chat_integration.json` | 277 | `json` (object, 10 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/auth_chat_validation.json` | 147 | `json` (object, 6 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/benchmark_comparison.json` | 35,833 | `json` (object, 8 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/best_model.txt` | 16 | `log/txt` (1L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/calibration_curves.png` | 222,291 | `png` (1600x1200 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cluster_fraud_distribution.png` | 144,461 | `png` (3000x1350 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_DenseMLP.png` | 43,696 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_GradientBoosting.png` | 45,557 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_LogisticRegression.png` | 44,922 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_RandomForest.png` | 45,613 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_SVM.png` | 42,889 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cm_XGBoost.png` | 43,965 | `png` (1100x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/concurrency_stress_test_results.json` | 547 | `json` (object, 12 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/correlation_matrix_heatmap.png` | 185,757 | `png` (2400x1950 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cross_paradigm_metrics.csv` | 6,340 | `csv` (26 rows x 20 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cross_paradigm_validation.json` | 5,921,907 | `json` (object, 10 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/cross_validation_results.json` | 2,685 | `json` (object, 6 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/decision_provider_validation.json` | 3,804 | `json` (object, 6 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/error_analysis_fp_fn.png` | 56,465 | `png` (1350x750 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/feature_importance_DenseMLP.png` | 116,604 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/feature_importance_GradientBoosting.png` | 113,615 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/feature_importance_RandomForest.png` | 84,088 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/feature_importance_XGBoost.png` | 87,526 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/four_paradigm_radar_comparison.png` | 383,048 | `png` (2100x2100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/four_regime_ablation_comparison.png` | 238,276 | `png` (3900x1560 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/income_vs_claim_amount_scatter.png` | 1,327,896 | `png` (2400x1650 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/indian_agentic_benchmark.json` | 23,165 | `json` (object, 8 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/latency_profile.json` | 1,876 | `json` (object, 2 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/latency_vs_performance.png` | 82,914 | `png` (1600x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/live_system_validation.json` | 12,581 | `json` (object, 6 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/model_comparison_f1.png` | 65,183 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/model_comparison_prauc.png` | 75,257 | `png` (1700x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/model_comparison_roc.png` | 45,841 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/model_results.csv` | 1,716 | `csv` (6 rows x 27 cols) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/model_results.json` | 4,891 | `json` (array, len=6) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/notebook_execution.json` | 1,501 | `json` (object, 6 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_DenseMLP.png` | 55,367 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_GradientBoosting.png` | 56,892 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_LogisticRegression.png` | 59,394 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_RandomForest.png` | 56,512 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_SVM.png` | 56,196 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/pr_XGBoost.png` | 54,050 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/result_analysis.txt` | 708 | `log/txt` (13L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_DenseMLP.png` | 67,121 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_GradientBoosting.png` | 71,440 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_LogisticRegression.png` | 70,286 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_RandomForest.png` | 68,531 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_SVM.png` | 66,177 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/roc_XGBoost.png` | 66,671 | `png` (1200x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/seed_verification.json` | 437 | `json` (object, 10 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/specialty_vs_claim_type_fraud_heatmap.png` | 134,637 | `png` (2250x1440 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/verified_cross_paradigm.png` | 116,453 | `png` (2860x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/verified_dataset.png` | 581,101 | `png` (2860x880 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/verified_latency.png` | 105,981 | `png` (2420x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/webapp_validation.json` | 6,580 | `json` (object, 8 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/age_distribution.png` | 52,772 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/claim_amount_by_target.png` | 31,782 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/claim_type_counts.png` | 36,949 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/claimstatus_target.png` | 40,879 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/cluster_target.png` | 35,126 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/correlation_heatmap.png` | 57,632 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/income_vs_amount.png` | 275,453 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/monthly_fraud_trend.png` | 68,187 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/specialty_target.png` | 50,942 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/evaluation/eda_plots/target_distribution.png` | 38,636 | `png` (1500x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/claims_adjudication.log` | 500,183 | `log/txt` (3429L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/cross_paradigm_validation.log` | 91,251 | `log/txt` (827L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/latency_submission.log` | 1,002 | `log/txt` (6L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/notebook_execution.log` | 7,458 | `log/txt` (159L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/pipeline.log` | 142,390 | `log/txt` (858L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/pipeline_run_20260913-032235.log` | 14,677 | `log/txt` (165L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/pipeline_run_20260913-044429.log` | 14,140 | `log/txt` (162L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/seed_submission.log` | 13,247 | `log/txt` (129L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/submission_training.log` | 23,349 | `log/txt` (156L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/training_metrics.json` | 15,452 | `json` (object, 2 keys) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/logs/webapp.log` | 153,047 | `log/txt` (932L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/DenseMLP.joblib` | 330,436 | `joblib` (MLPClassifier, 23 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/GradientBoosting.joblib` | 18,140 | `joblib` (HistGradientBoostingClassifier, 21 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/LogisticRegression.joblib` | 844 | `joblib` (LogisticRegression, 14 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/RandomForest.joblib` | 703,873 | `joblib` (RandomForestClassifier, 19 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/SVM.joblib` | 18,559 | `joblib` (SVC, 15 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/models/XGBoost.joblib` | 34,851 | `joblib` (XGBClassifier, 40 params) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/01_LogisticRegression.ipynb` | 10,374 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/02_RandomForest.ipynb` | 10,350 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/03_XGBoost.ipynb` | 10,661 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/04_SupportVectorMachine.ipynb` | 10,419 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/05_HistGradientBoosting.ipynb` | 10,498 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/06_Tabular_Deep_Learning_MLP.ipynb` | 10,763 | `ipynb` (nb 4.4, 11 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/07_Master_Benchmark_and_XAI.ipynb` | 4,497 | `ipynb` (nb 4.4, 5 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/GradientBoosting.ipynb` | 3,007 | `ipynb` (nb 4.4, 8 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/LogisticRegression.ipynb` | 3,022 | `ipynb` (nb 4.4, 8 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/RandomForest.ipynb` | 3,016 | `ipynb` (nb 4.4, 8 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/SVM.ipynb` | 3,008 | `ipynb` (nb 4.4, 8 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/notebooks/XGBoost.ipynb` | 2,998 | `ipynb` (nb 4.4, 8 cells, exec=0) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/IEEE_RESEARCH_PAPER.pdf` | 4,431,389 | `pdf` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/generate_paper_figures.py` | 5,978 | `py` (131L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/ieee_paper.tex` | 39,706 | `tex` (524L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/references.bib` | 5,448 | `bib` (178L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/billing_amount_distribution.png` | 126,411 | `png` (2100x1200 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/calibration_curves.png` | 222,291 | `png` (1600x1200 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/cluster_fraud_distribution.png` | 144,461 | `png` (3000x1350 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/correlation_matrix_heatmap.png` | 185,757 | `png` (2400x1950 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/error_analysis_fp_fn.png` | 92,720 | `png` (1800x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/feature_importance_DenseMLP.png` | 116,604 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/feature_importance_GradientBoosting.png` | 113,615 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/feature_importance_RandomForest.png` | 106,200 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/feature_importance_XGBoost.png` | 116,832 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/four_paradigm_radar_comparison.png` | 383,048 | `png` (2100x2100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/four_regime_ablation_comparison.png` | 238,276 | `png` (3900x1560 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/income_vs_claim_amount_scatter.png` | 1,327,896 | `png` (2400x1650 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/latency_vs_performance.png` | 82,914 | `png` (1600x1000 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/model_comparison_f1.png` | 105,588 | `png` (1800x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/model_comparison_prauc.png` | 75,257 | `png` (1700x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/model_comparison_roc.png` | 68,631 | `png` (1700x900 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/multi_model_pr.png` | 142,274 | `png` (1950x1500 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/multi_model_roc.png` | 146,652 | `png` (1950x1500 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/specialty_vs_claim_type_fraud_heatmap.png` | 134,637 | `png` (2250x1440 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/system_architecture.png` | 137,699 | `png` (3000x1350 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/verified_cross_paradigm.png` | 116,453 | `png` (2860x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/verified_dataset.png` | 581,101 | `png` (2860x880 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/paper/figures/verified_latency.png` | 105,981 | `png` (2420x1100 RGBA) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/comparison_plots.py` | 1,550 | `py` (36L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/create_notebooks.py` | 2,088 | `py` (42L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/cross_paradigm_validation.py` | 25,520 | `py` (414L, 1 class, 7 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/eda_plots.py` | 3,761 | `py` (109L, 0 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/error_analysis.py` | 2,931 | `py` (55L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/generate_additional_visualizations.py` | 16,415 | `py` (341L, 0 class, 8 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/generate_paper_pdf.py` | 73,517 | `py` (1257L, 0 class, 9 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/generate_technical_report_pdf.py` | 5,519 | `py` (74L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/preprocess.py` | 4,444 | `py` (98L, 0 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/run_full_pipeline.py` | 2,482 | `py` (52L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/run_webapp.py` | 733 | `py` (23L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/seed_database.py` | 6,625 | `py` (120L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/stress_test_concurrency.py` | 10,692 | `py` (262L, 0 class, 2 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/test_auth_and_chat.py` | 9,603 | `py` (181L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/test_live_server.py` | 17,532 | `py` (198L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/test_openrouter.py` | 13,602 | `py` (248L, 1 class, 2 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/test_webapp_comprehensive.py` | 21,026 | `py` (252L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/train_all_models.py` | 5,762 | `py` (98L, 0 class, 3 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/scripts/verify_notebooks.py` | 2,926 | `py` (69L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/__init__.py` | 84 | `py` (4L, 0 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/agentic_engine.py` | 48,904 | `py` (997L, 0 class, 16 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/auth_and_chat.py` | 27,378 | `py` (571L, 3 class, 20 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/billing_pdf_generator.py` | 13,565 | `py` (335L, 1 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/config.py` | 7,237 | `py` (175L, 0 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/data_loader.py` | 2,000 | `py` (59L, 0 class, 2 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/database.py` | 28,143 | `py` (712L, 0 class, 24 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/decision_model.py` | 29,208 | `py` (502L, 1 class, 3 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/document_verifier.py` | 11,105 | `py` (283L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/dossier_generator.py` | 13,351 | `py` (309L, 0 class, 1 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/evaluation.py` | 7,924 | `py` (213L, 0 class, 7 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/indian_agentic_seeder.py` | 22,994 | `py` (528L, 0 class, 5 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/logger.py` | 3,881 | `py` (105L, 0 class, 3 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/pipeline.py` | 14,861 | `py` (382L, 0 class, 2 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/preprocessor.py` | 13,639 | `py` (338L, 0 class, 6 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/xai.py` | 6,527 | `py` (139L, 0 class, 4 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/__init__.py` | 815 | `py` (24L, 0 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/base_model.py` | 21,844 | `py` (508L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/deep_learning.py` | 10,337 | `py` (223L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/gradient_boosting.py` | 7,962 | `py` (182L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/logistic_regression.py` | 9,708 | `py` (227L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/random_forest.py` | 10,541 | `py` (243L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/svm_model.py` | 7,695 | `py` (182L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/src/models/xgboost_model.py` | 10,228 | `py` (239L, 1 class, 0 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/app.py` | 71,531 | `py` (1575L, 3 class, 46 fn) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/app.css` | 41,447 | `css` (1L, 62 CSS vars) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/approaches.svg` | 1,233 | `svg` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/project-mark.svg` | 358 | `svg` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/research.js` | 12,476 | `js/ts` (188L, 0 exports, 0 routes) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/source.css` | 445 | `css` (9L, 0 CSS vars) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/vendor/chart.umd.js` | 206,279 | `js/ts` (14L, 0 exports, 0 routes) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/vendor/fontawesome.css` | 101,973 | `css` (9L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/vendor/webfonts/fa-brands-400.woff2` | 108,020 | `woff2` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/vendor/webfonts/fa-regular-400.woff2` | 24,948 | `woff2` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/static/vendor/webfonts/fa-solid-900.woff2` | 150,124 | `woff2` | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |
| `Approch-1/webapp/templates/index.html` | 277,204 | `html` (3737L) | [02_APPROACH_1_FILES.md](02_APPROACH_1_FILES.md) |

<details><summary><strong>Synthetic Core Billing PDFs (<code>Approch-1/database/benchmark_bills/BILL-BENCH-1001.pdf</code> .. <code>BILL-BENCH-1100.pdf</code>) — 100 files</strong></summary>

| Workspace Path | Size (B) | Artifact Summary |
|---|---:|---|
| `Approch-1/database/benchmark_bills/BILL-BENCH-1001.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1002.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1003.pdf` | 2,948 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1004.pdf` | 2,927 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1005.pdf` | 2,921 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1006.pdf` | 2,927 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1007.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1008.pdf` | 2,941 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1009.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1010.pdf` | 2,917 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1011.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1012.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1013.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1014.pdf` | 2,927 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1015.pdf` | 2,939 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1016.pdf` | 2,922 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1017.pdf` | 2,934 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1018.pdf` | 2,944 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1019.pdf` | 2,923 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1020.pdf` | 2,919 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1021.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1022.pdf` | 2,942 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1023.pdf` | 2,929 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1024.pdf` | 2,924 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1025.pdf` | 2,949 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1026.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1027.pdf` | 2,917 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1028.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1029.pdf` | 2,927 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1030.pdf` | 2,945 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1031.pdf` | 2,919 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1032.pdf` | 2,914 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1033.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1034.pdf` | 2,918 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1035.pdf` | 2,934 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1036.pdf` | 2,931 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1037.pdf` | 2,935 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1038.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1039.pdf` | 2,926 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1040.pdf` | 2,926 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1041.pdf` | 2,926 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1042.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1043.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1044.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1045.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1046.pdf` | 2,917 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1047.pdf` | 2,948 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1048.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1049.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1050.pdf` | 2,923 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1051.pdf` | 2,928 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1052.pdf` | 2,924 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1053.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1054.pdf` | 2,929 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1055.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1056.pdf` | 2,948 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1057.pdf` | 2,920 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1058.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1059.pdf` | 2,925 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1060.pdf` | 2,935 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1061.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1062.pdf` | 2,928 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1063.pdf` | 2,942 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1064.pdf` | 2,931 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1065.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1066.pdf` | 2,942 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1067.pdf` | 2,925 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1068.pdf` | 2,933 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1069.pdf` | 2,934 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1070.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1071.pdf` | 2,944 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1072.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1073.pdf` | 2,947 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1074.pdf` | 2,916 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1075.pdf` | 2,934 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1076.pdf` | 2,929 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1077.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1078.pdf` | 2,931 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1079.pdf` | 2,947 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1080.pdf` | 2,938 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1081.pdf` | 2,950 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1082.pdf` | 2,933 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1083.pdf` | 2,927 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1084.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1085.pdf` | 2,930 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1086.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1087.pdf` | 2,929 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1088.pdf` | 2,931 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1089.pdf` | 2,931 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1090.pdf` | 2,947 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1091.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1092.pdf` | 2,944 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1093.pdf` | 2,932 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1094.pdf` | 2,934 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1095.pdf` | 2,929 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1096.pdf` | 2,944 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1097.pdf` | 2,933 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1098.pdf` | 2,918 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1099.pdf` | 2,939 | `pdf` (synthetic core benchmark invoice) |
| `Approch-1/database/benchmark_bills/BILL-BENCH-1100.pdf` | 2,946 | `pdf` (synthetic core benchmark invoice) |

</details>

<details><summary><strong>Synthetic Indian Cohort Billing PDFs (<code>Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-*.pdf</code>) — 50 files</strong></summary>

| Workspace Path | Size (B) | Artifact Summary |
|---|---:|---|
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-002.pdf` | 2,969 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-005.pdf` | 2,961 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-006.pdf` | 2,988 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-007.pdf` | 3,007 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-009.pdf` | 2,961 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-011.pdf` | 2,966 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-012.pdf` | 2,990 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-013.pdf` | 2,963 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-014.pdf` | 2,989 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-019.pdf` | 2,971 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-023.pdf` | 2,977 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-026.pdf` | 2,966 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-029.pdf` | 2,967 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-030.pdf` | 2,983 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-032.pdf` | 2,975 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-034.pdf` | 2,975 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-035.pdf` | 2,969 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-037.pdf` | 2,971 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-038.pdf` | 2,978 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-039.pdf` | 3,003 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-041.pdf` | 3,005 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-044.pdf` | 2,996 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-045.pdf` | 2,969 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-046.pdf` | 2,963 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-FRAUD-048.pdf` | 2,981 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-001.pdf` | 2,974 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-003.pdf` | 2,978 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-004.pdf` | 2,975 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-008.pdf` | 2,960 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-010.pdf` | 2,998 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-015.pdf` | 2,958 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-016.pdf` | 2,957 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-017.pdf` | 2,958 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-018.pdf` | 2,958 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-020.pdf` | 2,978 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-021.pdf` | 2,978 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-022.pdf` | 2,964 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-024.pdf` | 2,956 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-025.pdf` | 2,958 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-027.pdf` | 2,973 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-028.pdf` | 2,973 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-031.pdf` | 2,995 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-033.pdf` | 2,960 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-036.pdf` | 2,963 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-040.pdf` | 2,953 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-042.pdf` | 2,963 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-043.pdf` | 2,953 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-047.pdf` | 2,978 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-049.pdf` | 2,993 | `pdf` (synthetic Indian agentic cohort invoice) |
| `Approch-1/database/benchmark_bills/extra_cohort/BILL_IND-AG-LEGIT-050.pdf` | 2,995 | `pdf` (synthetic Indian agentic cohort invoice) |

</details>

### Approach 2 — Deep Learning (`Approch-2-DL/`) — `35` files → [`03_APPROACH_2_FILES.md`](03_APPROACH_2_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `Approch-2-DL/requirements.txt` | 132 | `log/txt` (7L) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/evaluation/mlp_confusion_matrix.png` | 27,419 | `png` (750x600 RGBA) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/evaluation/mlp_pr_curve.png` | 31,091 | `png` (750x600 RGBA) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/evaluation/mlp_roc_curve.png` | 32,117 | `png` (750x600 RGBA) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/evaluation/mlp_training_history.png` | 35,692 | `png` (900x600 RGBA) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/logs/mlp_training_summary.json` | 449 | `json` (object, 15 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/logs/submission_training.log` | 4,906 | `log/txt` (143L) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/logs/training_history.json` | 9,995 | `json` (array, len=49) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/models/autoencoder/autoencoder_best.pt` | 14,411 | `pt` (2,599 params, 8 tensors) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/models/cnn1d/cnn1d_best.pt` | 65,591 | `pt` (15,345 params, 8 tensors) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/models/mlp/mlp_best.pt` | 19,873 | `pt` (4,033 params, 6 tensors) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/models/residualmlp/residualmlp_best.pt` | 80,161 | `pt` (18,625 params, 12 tensors) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/models/tabtransformer/tabtransformer_best.pt` | 351,993 | `pt` (84,993 params, 30 tensors) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/autoencoder_metrics.json` | 1,987 | `json` (object, 8 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/cnn1d_metrics.json` | 1,597 | `json` (object, 7 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/inference_smoke_test.json` | 154 | `json` (object, 4 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/mlp_metrics.csv` | 458 | `csv` (2 rows x 12 cols) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/mlp_metrics.json` | 2,102 | `json` (object, 8 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/residualmlp_metrics.json` | 1,619 | `json` (object, 7 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/tabtransformer_metrics.json` | 1,621 | `json` (object, 7 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/X_test.npy` | 156,728 | `npy` (shape=[675, 29], float64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/X_train.npy` | 730,928 | `npy` (shape=[3150, 29], float64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/X_val.npy` | 156,728 | `npy` (shape=[675, 29], float64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/contract_metadata.json` | 1,343 | `json` (object, 7 keys) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/feature_names.txt` | 703 | `log/txt` (29L) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/y_test.npy` | 5,528 | `npy` (shape=[675], int64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/y_train.npy` | 25,328 | `npy` (shape=[3150], int64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/results/processed/y_val.npy` | 5,528 | `npy` (shape=[675], int64) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/dl_advanced_models.py` | 4,705 | `py` (117L, 2 class, 0 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/dl_common.py` | 6,474 | `py` (173L, 2 class, 5 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/evaluate_mlp.py` | 6,228 | `py` (146L, 0 class, 3 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/submission_models.py` | 1,282 | `py` (30L, 3 class, 1 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/train_advanced.py` | 12,292 | `py` (302L, 0 class, 0 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/train_mlp.py` | 5,384 | `py` (153L, 0 class, 2 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |
| `Approch-2-DL/scripts/train_supervised.py` | 6,452 | `py` (173L, 0 class, 2 fn) | [03_APPROACH_2_FILES.md](03_APPROACH_2_FILES.md) |

### Approach 3 — Agentic AI (`Approach-3-Agentic-AI/`) — `8` files → [`04_APPROACH_3_FILES.md`](04_APPROACH_3_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `Approach-3-Agentic-AI/requirements.txt` | 33 | `log/txt` (4L) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/run_agentic.py` | 480 | `py` (11L, 0 class, 0 fn) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/app/__init__.py` | 75 | `py` (1L, 0 class, 0 fn) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/app/main.py` | 1,322 | `py` (35L, 0 class, 2 fn) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/app/api/predict.py` | 9,449 | `py` (188L, 2 class, 3 fn) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/app/services/xai_service.py` | 3,525 | `py` (80L, 1 class, 2 fn) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json` | 1,760 | `json` (object, 6 keys) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |
| `Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png` | 180,474 | `png` (3660x1440 RGBA) | [04_APPROACH_3_FILES.md](04_APPROACH_3_FILES.md) |

### Backend Express API Gateway (`backend/node-api/`) — `25` files → [`05_BACKEND_FILES.md`](05_BACKEND_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `backend/node-api/.env` | 3,832 | `env` (25 variable names; values redacted) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/package-lock.json` | 66,496 | `json` (object, 5 keys) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/package.json` | 511 | `json` (object, 7 keys) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/tsconfig.json` | 317 | `json` (object, 2 keys) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/env.js` | 1,003 | `js/ts` (28L, 1 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/server.js` | 1,754 | `js/ts` (30L, 0 exports, 5 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/agentic/predict.js` | 6,772 | `js/ts` (153L, 1 exports, 1 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/routes/auth.js` | 15,936 | `js/ts` (407L, 3 exports, 7 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/routes/chat.js` | 10,278 | `js/ts` (206L, 1 exports, 1 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/routes/health.js` | 161 | `js/ts` (5L, 1 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/routes/ml.js` | 5,299 | `js/ts` (129L, 1 exports, 6 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/dist/shared/schemas.js` | 11 | `js/ts` (1L, 0 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/shared/schemas.ts` | 527 | `js/ts` (25L, 2 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/env.ts` | 979 | `js/ts` (29L, 1 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/server.ts` | 1,829 | `js/ts` (35L, 0 exports, 5 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/agentic/predict.ts` | 6,587 | `js/ts` (181L, 1 exports, 1 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/controllers/.gitkeep` | 0 | `.gitkeep` | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/middleware/.gitkeep` | 0 | `.gitkeep` | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/routes/auth.ts` | 16,094 | `js/ts` (467L, 4 exports, 7 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/routes/chat.ts` | 9,472 | `js/ts` (221L, 1 exports, 1 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/routes/health.ts` | 164 | `js/ts` (7L, 1 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/routes/ml.ts` | 5,284 | `js/ts` (134L, 1 exports, 6 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/schemas/.gitkeep` | 0 | `.gitkeep` | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/services/.gitkeep` | 0 | `.gitkeep` | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |
| `backend/node-api/src/shared/schemas.ts` | 529 | `js/ts` (25L, 2 exports, 0 routes) | [05_BACKEND_FILES.md](05_BACKEND_FILES.md) |

### React TypeScript SPA (`frontend/`) — `41` files → [`06_FRONTEND_FILES.md`](06_FRONTEND_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `frontend/index.html` | 768 | `html` (15L) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/package-lock.json` | 41,774 | `json` (object, 5 keys) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/package.json` | 480 | `json` (object, 7 keys) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/tsconfig.app.json` | 599 | `json` (object, 2 keys) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/tsconfig.json` | 126 | `json` (object, 2 keys) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/tsconfig.node.json` | 429 | `json` (object, 2 keys) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/vite.config.ts` | 403 | `js/ts` (19L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/dist/index.html` | 866 | `html` (17L) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/dist/assets/index-Cbhi16vR.css` | 22,060 | `css` (1L, 18 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/dist/assets/index-D5jLWgzj.js` | 275,630 | `js/ts` (9L, 0 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/App.tsx` | 2,295 | `js/ts` (63L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/main.tsx` | 241 | `js/ts` (10L, 0 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles.css` | 32,668 | `css` (1129L, 18 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/types.ts` | 2,316 | `js/ts` (89L, 5 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/vite-env.d.ts` | 39 | `js/ts` (1L, 0 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/components/AgentCard.tsx` | 1,281 | `js/ts` (41L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/components/AuditTrail.tsx` | 5,173 | `js/ts` (157L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/components/ChatBox.tsx` | 9,378 | `js/ts` (309L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/components/ScoreGauge.tsx` | 2,726 | `js/ts` (97L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/data/agents.ts` | 1,316 | `js/ts` (56L, 3 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/pages/AgenticDashboard.tsx` | 4,858 | `js/ts` (142L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/agentic/pages/ClaimInputForm.tsx` | 9,931 | `js/ts` (260L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/components/AuthPanel.tsx` | 5,505 | `js/ts` (105L, 2 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/components/ExecutionLog.tsx` | 5,329 | `js/ts` (104L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/components/Icons.tsx` | 7,284 | `js/ts` (285L, 29 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/components/PipelinePreview.tsx` | 1,800 | `js/ts` (55L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/components/ThemeToggle.tsx` | 735 | `js/ts` (25L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/lib/api.ts` | 4,279 | `js/ts` (172L, 10 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/lib/auth.ts` | 3,212 | `js/ts` (100L, 8 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/lib/useApiHealth.ts` | 716 | `js/ts` (29L, 2 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/lib/useScrollReveal.ts` | 971 | `js/ts` (32L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/lib/useTheme.ts` | 1,269 | `js/ts` (45L, 2 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/pages/AgenticPage.tsx` | 13,505 | `js/ts` (267L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/pages/ClassicalMLPage.tsx` | 18,024 | `js/ts` (394L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/pages/DLPage.tsx` | 17,057 | `js/ts` (362L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/pages/HomePage.tsx` | 8,488 | `js/ts` (108L, 1 exports, 0 routes) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles/base.css` | 9,808 | `css` (473L, 56 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles/chat.css` | 9,160 | `css` (413L, 0 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles/forms.css` | 17,077 | `css` (845L, 0 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles/layout.css` | 20,042 | `css` (965L, 5 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |
| `frontend/src/styles/responsive.css` | 3,947 | `css` (242L, 0 CSS vars) | [06_FRONTEND_FILES.md](06_FRONTEND_FILES.md) |

### FastAPI ML Inference Microservice (`ml-service/`) — `13` files → [`07_ML_SERVICE_FILES.md`](07_ML_SERVICE_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `ml-service/requirements.txt` | 111 | `log/txt` (7L) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/smoke_test.py` | 1,402 | `py` (46L, 0 class, 1 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/__init__.py` | 0 | `py` (0L, 0 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/main.py` | 1,071 | `py` (25L, 0 class, 1 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/api/__init__.py` | 0 | `py` (0L, 0 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/api/health.py` | 145 | `py` (8L, 0 class, 1 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/api/predictions.py` | 2,922 | `py` (62L, 0 class, 3 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/schemas/__init__.py` | 113 | `py` (3L, 0 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/schemas/claims.py` | 2,835 | `py` (61L, 2 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/services/__init__.py` | 0 | `py` (0L, 0 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/services/classical_service.py` | 4,755 | `py` (119L, 0 class, 4 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/services/dl_service.py` | 7,299 | `py` (191L, 0 class, 5 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |
| `ml-service/app/services/mlp_service.py` | 5,733 | `py` (146L, 1 class, 0 fn) | [07_ML_SERVICE_FILES.md](07_ML_SERVICE_FILES.md) |

### Standalone Submission & Browser Lab (`submission/`) — `414` files → [`08_SUBMISSION_FILES.md`](08_SUBMISSION_FILES.md)

| Workspace Path | Size (B) | Artifact Summary | Subsystem Spec |
|---|---:|---|---|
| `submission/.gitignore` | 27 | `.gitignore` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/START_DEMO.ps1` | 919 | `ps1` (19L) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/requirements-lock.txt` | 877 | `log/txt` (48L) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/requirements.txt` | 89 | `log/txt` (11L) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_X_test.npy` | 78,428 | `npy` (shape=[675, 29], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_X_train.npy` | 365,528 | `npy` (shape=[3150, 29], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_X_val.npy` | 78,428 | `npy` (shape=[675, 29], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_y_test.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/baseline_y_val.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_X_test.npy` | 75,728 | `npy` (shape=[675, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_X_train.npy` | 352,928 | `npy` (shape=[3150, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_X_val.npy` | 75,728 | `npy` (shape=[675, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_y_test.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/intake_y_val.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_X_test.npy` | 73,028 | `npy` (shape=[675, 27], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_X_train.npy` | 340,328 | `npy` (shape=[3150, 27], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_X_val.npy` | 73,028 | `npy` (shape=[675, 27], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_y_test.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/no_amount_y_val.npy` | 5,528 | `npy` (shape=[675], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_X_test.npy` | 75,280 | `npy` (shape=[671, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_X_train.npy` | 353,152 | `npy` (shape=[3152, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_X_val.npy` | 75,952 | `npy` (shape=[677, 28], float32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_y_test.npy` | 5,496 | `npy` (shape=[671], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_y_train.npy` | 25,344 | `npy` (shape=[3152], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/data/temporal_y_val.npy` | 5,544 | `npy` (shape=[677], int64) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/IEEE_RESEARCH_PAPER.pdf` | 4,431,389 | `pdf` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/Presentation.pptx` | 3,087,287 | `pptx` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/Project_Report.docx` | 492,521 | `docx` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/Research_Paper.docx` | 49,269 | `docx` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/Submission_Package.zip` | 22,030,365 | `zip` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/deliverables/TECHNICAL_REPORT.pdf` | 584,272 | `pdf` | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/ap_comparison.png` | 52,706 | `png` (1800x920 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/billing_amount_distribution.png` | 126,411 | `png` (2100x1200 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/calibration_curves.png` | 223,330 | `png` (1600x1200 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/cluster_fraud_distribution.png` | 144,461 | `png` (3000x1350 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/confusion_matrix.png` | 36,097 | `png` (900x720 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/correlation_matrix_heatmap.png` | 185,757 | `png` (2400x1950 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/error_analysis_fp_fn.png` | 92,720 | `png` (1800x1000 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/feature_importance_DenseMLP.png` | 116,604 | `png` (1800x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/feature_importance_GradientBoosting.png` | 113,615 | `png` (1800x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/feature_importance_RandomForest.png` | 106,200 | `png` (1800x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/feature_importance_XGBoost.png` | 116,832 | `png` (1800x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/four_paradigm_radar_comparison.png` | 383,048 | `png` (2100x2100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/income_vs_claim_amount_scatter.png` | 1,327,896 | `png` (2400x1650 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/latency_vs_performance.png` | 82,914 | `png` (1600x1000 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/model_comparison_f1.png` | 105,588 | `png` (1800x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/model_comparison_prauc.png` | 75,257 | `png` (1700x900 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/model_comparison_roc.png` | 68,631 | `png` (1700x900 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/multi_model_pr.png` | 142,274 | `png` (1950x1500 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/multi_model_roc.png` | 146,652 | `png` (1950x1500 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/neural_training.png` | 67,245 | `png` (1400x720 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/selected_curves.png` | 71,021 | `png` (1800x720 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/sensitivity.png` | 40,923 | `png` (1440x740 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/specialty_vs_claim_type_fraud_heatmap.png` | 134,637 | `png` (2250x1440 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/system_architecture.png` | 137,699 | `png` (3000x1350 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/verified_cross_paradigm.png` | 116,453 | `png` (2860x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/verified_dataset.png` | 581,101 | `png` (2860x880 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/figures/verified_latency.png` | 105,981 | `png` (2420x1100 RGBA) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/CNN1D.pt` | 64,753 | `pt` (15,345 params, 8 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/GradientBoosting.joblib` | 72,352 | `joblib` (HistGradientBoostingClassifier, 21 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/MLP.pt` | 18,981 | `pt` (4,033 params, 6 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/RandomForest.joblib` | 3,465,913 | `joblib` (RandomForestClassifier, 19 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/ResidualMLP.pt` | 79,687 | `pt` (18,625 params, 12 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/SVM.joblib` | 96,475 | `joblib` (SVC, 15 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/XGBoost.joblib` | 91,650 | `joblib` (XGBClassifier, 40 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/contract.json` | 1,605 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/baseline/preprocessor.joblib` | 5,598 | `joblib` (ColumnTransformer, 44 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/CNN1D.pt` | 62,705 | `pt` (14,833 params, 8 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/GradientBoosting.joblib` | 72,256 | `joblib` (HistGradientBoostingClassifier, 21 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/MLP.pt` | 18,725 | `pt` (3,969 params, 6 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/RandomForest.joblib` | 4,147,513 | `joblib` (RandomForestClassifier, 19 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/ResidualMLP.pt` | 79,431 | `pt` (18,561 params, 12 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/SVM.joblib` | 111,755 | `joblib` (SVC, 15 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/XGBoost.joblib` | 91,786 | `joblib` (XGBClassifier, 40 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/contract.json` | 1,584 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/intake/preprocessor.joblib` | 5,558 | `joblib` (ColumnTransformer, 44 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/CNN1D.pt` | 60,657 | `pt` (14,321 params, 8 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/GradientBoosting.joblib` | 369,104 | `joblib` (HistGradientBoostingClassifier, 21 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/MLP.pt` | 18,469 | `pt` (3,905 params, 6 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/RandomForest.joblib` | 11,570,233 | `joblib` (RandomForestClassifier, 19 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/ResidualMLP.pt` | 79,175 | `pt` (18,497 params, 12 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/SVM.joblib` | 247,627 | `joblib` (SVC, 15 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/XGBoost.joblib` | 246,245 | `joblib` (XGBClassifier, 40 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/contract.json` | 1,559 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/no_amount/preprocessor.joblib` | 5,502 | `joblib` (ColumnTransformer, 44 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/CNN1D.pt` | 62,705 | `pt` (14,833 params, 8 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/GradientBoosting.joblib` | 69,568 | `joblib` (HistGradientBoostingClassifier, 21 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/MLP.pt` | 18,725 | `pt` (3,969 params, 6 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/RandomForest.joblib` | 4,603,849 | `joblib` (RandomForestClassifier, 19 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/ResidualMLP.pt` | 79,431 | `pt` (18,561 params, 12 tensors) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/SVM.joblib` | 116,395 | `joblib` (SVC, 15 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/XGBoost.joblib` | 87,571 | `joblib` (XGBClassifier, 40 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/contract.json` | 1,584 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/models/temporal/preprocessor.joblib` | 5,555 | `joblib` (ColumnTransformer, 44 params) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/analysis.json` | 3,726 | `json` (object, 3 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/baseline_CNN1D_training.json` | 8,454 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/baseline_MLP_training.json` | 7,393 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/baseline_ResidualMLP_training.json` | 8,636 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/bootstrap.json` | 358 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/browser_parity.json` | 2,703 | `json` (array, len=18) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/dataset_audit.json` | 2,681 | `json` (object, 17 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/deployment.json` | 414 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/intake_CNN1D_training.json` | 10,764 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/intake_MLP_training.json` | 6,347 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/intake_ResidualMLP_training.json` | 6,333 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/legacy_artifact_audit.json` | 3,069 | `json` (array, len=6) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/metrics.csv` | 22,645 | `csv` (128 rows x 19 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/metrics.json` | 64,461 | `json` (array, len=128) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/no_amount_CNN1D_training.json` | 5,137 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/no_amount_MLP_training.json` | 3,069 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/no_amount_ResidualMLP_training.json` | 4,588 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/package_manifest.json` | 37,946 | `json` (object, 2 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/predictions.csv` | 2,234,872 | `csv` (43184 rows x 6 cols) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/registry.json` | 4,641 | `json` (array, len=32) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/run_manifest.json` | 804 | `json` (object, 9 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/selection.json` | 245 | `json` (object, 6 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/temporal_CNN1D_training.json` | 4,681 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/temporal_MLP_training.json` | 4,336 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/temporal_ResidualMLP_training.json` | 4,676 | `json` (object, 4 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/results/verification.json` | 3,644 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/build_all_approaches_ppt.py` | 37,194 | `py` (689L, 0 class, 6 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/build_documents.py` | 37,882 | `py` (294L, 0 class, 11 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/build_presentation.mjs` | 15,798 | `js/ts` (192L, 0 exports, 0 routes) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/check_browser.mjs` | 1,408 | `js/ts` (21L, 0 exports, 0 routes) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/common.py` | 3,203 | `py` (63L, 0 class, 5 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/evaluate_legacy.py` | 1,639 | `py` (31L, 0 class, 1 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/export_browser.py` | 4,151 | `py` (62L, 0 class, 3 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/make_figures.py` | 4,949 | `py` (58L, 0 class, 1 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/package_submission.py` | 2,000 | `py` (36L, 0 class, 1 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/render_word.ps1` | 1,027 | `ps1` (23L) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/run_pipeline.py` | 11,481 | `py` (161L, 0 class, 4 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/serve.py` | 2,976 | `py` (62L, 2 class, 4 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/scripts/verify.py` | 3,079 | `py` (48L, 0 class, 1 fn) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/engine.mjs` | 3,113 | `js/ts` (43L, 3 exports, 0 routes) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/.openai/hosting.json` | 106 | `json` (object, 2 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/app.mjs` | 7,206 | `js/ts` (34L, 0 exports, 0 routes) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/engine.mjs` | 3,113 | `js/ts` (43L, 3 exports, 0 routes) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/examples.json` | 759 | `json` (object, 2 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/index.html` | 8,563 | `html` (23L) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/results.json` | 79,082 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/style.css` | 7,032 | `css` (2L, 6 CSS vars) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_CNN1D.json` | 479,886 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_GradientBoosting.json` | 140,009 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_LogisticRegression.json` | 962 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_MLP.json` | 124,647 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_RandomForest.json` | 3,309,499 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_ResidualMLP.json` | 575,426 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_SVM.json` | 187,620 | `json` (object, 10 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_XGBoost.json` | 68,606 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/baseline_contract.json` | 1,239 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_CNN1D.json` | 463,345 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_GradientBoosting.json` | 140,007 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_LogisticRegression.json` | 943 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_MLP.json` | 122,583 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_RandomForest.json` | 3,968,862 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_ResidualMLP.json` | 573,750 | `json` (object, 7 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_SVM.json` | 212,212 | `json` (object, 10 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_XGBoost.json` | 69,297 | `json` (object, 8 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |
| `submission/website/dist/models/intake_contract.json` | 1,174 | `json` (object, 5 keys) | [08_SUBMISSION_FILES.md](08_SUBMISSION_FILES.md) |

<details><summary><strong>Submission Build Intermediates (<code>submission/.build/**</code>, git-ignored) — 244 non-.md files</strong></summary>

| Workspace Path | Size (B) | Artifact Summary |
|---|---:|---|
| `submission/.build/browser_fixtures.json` | 5,921,627 | `json` (array, len=16) |
| `submission/.build/build_presentation.mjs` | 15,285 | `js/ts` (187L, 0 exports, 0 routes) |
| `submission/.build/candidate.pptx` | 134,915 | `pptx` |
| `submission/.build/candidate.pptx.inspect.ndjson` | 37,334 | `ndjson` |
| `submission/.build/check_package.py` | 615 | `py` (14L, 0 class, 0 fn) |
| `submission/.build/final_content_corrections.py` | 1,796 | `py` (11L, 0 class, 0 fn) |
| `submission/.build/fix_repair_script.py` | 757 | `py` (13L, 0 class, 0 fn) |
| `submission/.build/preprocessing_fixtures.json` | 1,252,085 | `json` (array, len=2) |
| `submission/.build/presentation.validation.json` | 9,752 | `json` (object, 13 keys) |
| `submission/.build/reference.png` | 290,138 | `png` (928x1200 RGB) |
| `submission/.build/render_final.mjs` | 630 | `js/ts` (8L, 0 exports, 0 routes) |
| `submission/.build/repair_manuscript.py` | 11,724 | `py` (63L, 0 class, 0 fn) |
| `submission/.build/repair_manuscript_followup.py` | 4,291 | `py` (32L, 0 class, 0 fn) |
| `submission/.build/site-deploy.tar.gz` | 1,730,272 | `gz` |
| `submission/.build/Project_Report/Project_Report.pdf` | 652,189 | `pdf` |
| `submission/.build/Project_Report/page-01.png` | 149,582 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-02.png` | 156,160 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-03.png` | 133,848 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-04.png` | 158,718 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-05.png` | 177,632 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-06.png` | 170,047 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-07.png` | 184,581 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-08.png` | 160,942 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-09.png` | 141,622 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-10.png` | 149,086 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-11.png` | 166,790 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-12.png` | 172,311 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-13.png` | 142,085 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-14.png` | 163,412 | `png` (991x1400 RGB) |
| `submission/.build/Project_Report/page-15.png` | 137,963 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/Research_Paper.pdf` | 269,343 | `pdf` |
| `submission/.build/Research_Paper/page-1.png` | 221,427 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-2.png` | 217,130 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-3.png` | 175,050 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-4.png` | 201,559 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-5.png` | 163,710 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-6.png` | 216,033 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-7.png` | 245,390 | `png` (991x1400 RGB) |
| `submission/.build/Research_Paper/page-8.png` | 240,173 | `png` (991x1400 RGB) |
| `submission/.build/final-slides/slide-01.png` | 36,395 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-02.png` | 55,119 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-03.png` | 63,903 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-04.png` | 70,863 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-05.png` | 65,631 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-06.png` | 59,610 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-07.png` | 49,692 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-08.png` | 47,491 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-09.png` | 68,636 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-10.png` | 62,609 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-11.png` | 55,030 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-12.png` | 78,376 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-13.png` | 41,037 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-14.png` | 46,043 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-15.png` | 70,789 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-16.png` | 201,705 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-17.png` | 69,376 | `png` (1280x720 RGBA) |
| `submission/.build/final-slides/slide-18.png` | 61,997 | `png` (1280x720 RGBA) |
| `submission/.build/portable-test/Health Insurance Fraud Claims.xlsx` | 886,099 | `xlsx` |
| `submission/.build/portable-test/Approch-1/data/processed/X_test.csv` | 53,254 | `csv` (675 rows x 13 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/X_test.npy` | 156,728 | `npy` (shape=[675, 29], float64) |
| `submission/.build/portable-test/Approch-1/data/processed/X_train.csv` | 247,340 | `csv` (3150 rows x 13 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/X_train.npy` | 730,928 | `npy` (shape=[3150, 29], float64) |
| `submission/.build/portable-test/Approch-1/data/processed/X_val.csv` | 53,252 | `csv` (675 rows x 13 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/X_val.npy` | 156,728 | `npy` (shape=[675, 29], float64) |
| `submission/.build/portable-test/Approch-1/data/processed/feature_names.txt` | 675 | `log/txt` (29L) |
| `submission/.build/portable-test/Approch-1/data/processed/preprocessor.joblib` | 4,297 | `joblib` (ColumnTransformer, 20 params) |
| `submission/.build/portable-test/Approch-1/data/processed/y_test.csv` | 1,357 | `csv` (675 rows x 1 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/y_test.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/Approch-1/data/processed/y_train.csv` | 6,307 | `csv` (3150 rows x 1 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/y_train.npy` | 25,328 | `npy` (shape=[3150], int64) |
| `submission/.build/portable-test/Approch-1/data/processed/y_val.csv` | 1,357 | `csv` (675 rows x 1 cols) |
| `submission/.build/portable-test/Approch-1/data/processed/y_val.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/Approch-1/data/raw/Health Insurance Fraud Claims.xlsx` | 886,099 | `xlsx` |
| `submission/.build/portable-test/Approch-1/models/GradientBoosting.joblib` | 72,352 | `joblib` (HistGradientBoostingClassifier, 21 params) |
| `submission/.build/portable-test/Approch-1/models/LogisticRegression.joblib` | 1,103 | `joblib` (LogisticRegression, 14 params) |
| `submission/.build/portable-test/Approch-1/models/RandomForest.joblib` | 3,465,961 | `joblib` (RandomForestClassifier, 19 params) |
| `submission/.build/portable-test/Approch-1/models/SVM.joblib` | 96,459 | `joblib` (SVC, 15 params) |
| `submission/.build/portable-test/Approch-1/models/XGBoost.joblib` | 85,788 | `joblib` (XGBClassifier, 41 params) |
| `submission/.build/portable-test/Approch-2-DL/models/mlp/mlp_best.pt` | 19,873 | `pt` (4,033 params, 6 tensors) |
| `submission/.build/portable-test/Approch-2-DL/scripts/dl_common.py` | 6,292 | `py` (170L, 2 class, 5 fn) |
| `submission/.build/portable-test/Approch-2-DL/scripts/submission_models.py` | 1,282 | `py` (30L, 3 class, 1 fn) |
| `submission/.build/portable-test/submission/.gitignore` | 27 | `.gitignore` |
| `submission/.build/portable-test/submission/START_DEMO.ps1` | 452 | `ps1` (9L) |
| `submission/.build/portable-test/submission/requirements-lock.txt` | 877 | `log/txt` (48L) |
| `submission/.build/portable-test/submission/requirements.txt` | 89 | `log/txt` (11L) |
| `submission/.build/portable-test/submission/data/baseline_X_test.npy` | 78,428 | `npy` (shape=[675, 29], float32) |
| `submission/.build/portable-test/submission/data/baseline_X_train.npy` | 365,528 | `npy` (shape=[3150, 29], float32) |
| `submission/.build/portable-test/submission/data/baseline_X_val.npy` | 78,428 | `npy` (shape=[675, 29], float32) |
| `submission/.build/portable-test/submission/data/baseline_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) |
| `submission/.build/portable-test/submission/data/baseline_y_test.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/baseline_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) |
| `submission/.build/portable-test/submission/data/baseline_y_val.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/intake_X_test.npy` | 75,728 | `npy` (shape=[675, 28], float32) |
| `submission/.build/portable-test/submission/data/intake_X_train.npy` | 352,928 | `npy` (shape=[3150, 28], float32) |
| `submission/.build/portable-test/submission/data/intake_X_val.npy` | 75,728 | `npy` (shape=[675, 28], float32) |
| `submission/.build/portable-test/submission/data/intake_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) |
| `submission/.build/portable-test/submission/data/intake_y_test.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/intake_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) |
| `submission/.build/portable-test/submission/data/intake_y_val.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/no_amount_X_test.npy` | 73,028 | `npy` (shape=[675, 27], float32) |
| `submission/.build/portable-test/submission/data/no_amount_X_train.npy` | 340,328 | `npy` (shape=[3150, 27], float32) |
| `submission/.build/portable-test/submission/data/no_amount_X_val.npy` | 73,028 | `npy` (shape=[675, 27], float32) |
| `submission/.build/portable-test/submission/data/no_amount_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) |
| `submission/.build/portable-test/submission/data/no_amount_y_test.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/no_amount_y_train.npy` | 25,328 | `npy` (shape=[3150], int64) |
| `submission/.build/portable-test/submission/data/no_amount_y_val.npy` | 5,528 | `npy` (shape=[675], int64) |
| `submission/.build/portable-test/submission/data/temporal_X_test.npy` | 75,280 | `npy` (shape=[671, 28], float32) |
| `submission/.build/portable-test/submission/data/temporal_X_train.npy` | 353,152 | `npy` (shape=[3152, 28], float32) |
| `submission/.build/portable-test/submission/data/temporal_X_val.npy` | 75,952 | `npy` (shape=[677, 28], float32) |
| `submission/.build/portable-test/submission/data/temporal_split_manifest.csv` | 217,398 | `csv` (4500 rows x 3 cols) |
| `submission/.build/portable-test/submission/data/temporal_y_test.npy` | 5,496 | `npy` (shape=[671], int64) |
| `submission/.build/portable-test/submission/data/temporal_y_train.npy` | 25,344 | `npy` (shape=[3152], int64) |
| `submission/.build/portable-test/submission/data/temporal_y_val.npy` | 5,544 | `npy` (shape=[677], int64) |
| `submission/.build/portable-test/submission/deliverables/Presentation.pptx` | 140,283 | `pptx` |
| `submission/.build/portable-test/submission/deliverables/Project_Report.docx` | 246,211 | `docx` |
| `submission/.build/portable-test/submission/deliverables/Research_Paper.docx` | 121,675 | `docx` |
| `submission/.build/portable-test/submission/figures/ap_comparison.png` | 52,706 | `png` (1800x920 RGBA) |
| `submission/.build/portable-test/submission/figures/confusion_matrix.png` | 36,097 | `png` (900x720 RGBA) |
| `submission/.build/portable-test/submission/figures/neural_training.png` | 67,245 | `png` (1400x720 RGBA) |
| `submission/.build/portable-test/submission/figures/selected_curves.png` | 71,021 | `png` (1800x720 RGBA) |
| `submission/.build/portable-test/submission/figures/sensitivity.png` | 40,923 | `png` (1440x740 RGBA) |
| `submission/.build/portable-test/submission/figures/website_demo.png` | 62,521 | `png` (1265x712 RGB) |
| `submission/.build/portable-test/submission/models/baseline/CNN1D.pt` | 64,753 | `pt` (15,345 params, 8 tensors) |
| `submission/.build/portable-test/submission/models/baseline/GradientBoosting.joblib` | 72,352 | `joblib` (HistGradientBoostingClassifier, 21 params) |
| `submission/.build/portable-test/submission/models/baseline/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) |
| `submission/.build/portable-test/submission/models/baseline/MLP.pt` | 18,981 | `pt` (4,033 params, 6 tensors) |
| `submission/.build/portable-test/submission/models/baseline/RandomForest.joblib` | 3,465,913 | `joblib` (RandomForestClassifier, 19 params) |
| `submission/.build/portable-test/submission/models/baseline/ResidualMLP.pt` | 79,687 | `pt` (18,625 params, 12 tensors) |
| `submission/.build/portable-test/submission/models/baseline/SVM.joblib` | 96,475 | `joblib` (SVC, 15 params) |
| `submission/.build/portable-test/submission/models/baseline/XGBoost.joblib` | 91,650 | `joblib` (XGBClassifier, 40 params) |
| `submission/.build/portable-test/submission/models/baseline/contract.json` | 1,605 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/models/baseline/preprocessor.joblib` | 5,598 | `joblib` (ColumnTransformer, 44 params) |
| `submission/.build/portable-test/submission/models/intake/CNN1D.pt` | 62,705 | `pt` (14,833 params, 8 tensors) |
| `submission/.build/portable-test/submission/models/intake/GradientBoosting.joblib` | 72,256 | `joblib` (HistGradientBoostingClassifier, 21 params) |
| `submission/.build/portable-test/submission/models/intake/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) |
| `submission/.build/portable-test/submission/models/intake/MLP.pt` | 18,725 | `pt` (3,969 params, 6 tensors) |
| `submission/.build/portable-test/submission/models/intake/RandomForest.joblib` | 4,147,513 | `joblib` (RandomForestClassifier, 19 params) |
| `submission/.build/portable-test/submission/models/intake/ResidualMLP.pt` | 79,431 | `pt` (18,561 params, 12 tensors) |
| `submission/.build/portable-test/submission/models/intake/SVM.joblib` | 111,755 | `joblib` (SVC, 15 params) |
| `submission/.build/portable-test/submission/models/intake/XGBoost.joblib` | 91,786 | `joblib` (XGBClassifier, 40 params) |
| `submission/.build/portable-test/submission/models/intake/contract.json` | 1,584 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/models/intake/preprocessor.joblib` | 5,558 | `joblib` (ColumnTransformer, 44 params) |
| `submission/.build/portable-test/submission/models/no_amount/CNN1D.pt` | 60,657 | `pt` (14,321 params, 8 tensors) |
| `submission/.build/portable-test/submission/models/no_amount/GradientBoosting.joblib` | 369,104 | `joblib` (HistGradientBoostingClassifier, 21 params) |
| `submission/.build/portable-test/submission/models/no_amount/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) |
| `submission/.build/portable-test/submission/models/no_amount/MLP.pt` | 18,469 | `pt` (3,905 params, 6 tensors) |
| `submission/.build/portable-test/submission/models/no_amount/RandomForest.joblib` | 11,570,233 | `joblib` (RandomForestClassifier, 19 params) |
| `submission/.build/portable-test/submission/models/no_amount/ResidualMLP.pt` | 79,175 | `pt` (18,497 params, 12 tensors) |
| `submission/.build/portable-test/submission/models/no_amount/SVM.joblib` | 247,627 | `joblib` (SVC, 15 params) |
| `submission/.build/portable-test/submission/models/no_amount/XGBoost.joblib` | 246,245 | `joblib` (XGBClassifier, 40 params) |
| `submission/.build/portable-test/submission/models/no_amount/contract.json` | 1,559 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/models/no_amount/preprocessor.joblib` | 5,502 | `joblib` (ColumnTransformer, 44 params) |
| `submission/.build/portable-test/submission/models/temporal/CNN1D.pt` | 62,705 | `pt` (14,833 params, 8 tensors) |
| `submission/.build/portable-test/submission/models/temporal/GradientBoosting.joblib` | 69,568 | `joblib` (HistGradientBoostingClassifier, 21 params) |
| `submission/.build/portable-test/submission/models/temporal/LogisticRegression.joblib` | 971 | `joblib` (LogisticRegression, 14 params) |
| `submission/.build/portable-test/submission/models/temporal/MLP.pt` | 18,725 | `pt` (3,969 params, 6 tensors) |
| `submission/.build/portable-test/submission/models/temporal/RandomForest.joblib` | 4,603,849 | `joblib` (RandomForestClassifier, 19 params) |
| `submission/.build/portable-test/submission/models/temporal/ResidualMLP.pt` | 79,431 | `pt` (18,561 params, 12 tensors) |
| `submission/.build/portable-test/submission/models/temporal/SVM.joblib` | 116,395 | `joblib` (SVC, 15 params) |
| `submission/.build/portable-test/submission/models/temporal/XGBoost.joblib` | 87,571 | `joblib` (XGBClassifier, 40 params) |
| `submission/.build/portable-test/submission/models/temporal/contract.json` | 1,584 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/models/temporal/preprocessor.joblib` | 5,555 | `joblib` (ColumnTransformer, 44 params) |
| `submission/.build/portable-test/submission/results/analysis.json` | 3,726 | `json` (object, 3 keys) |
| `submission/.build/portable-test/submission/results/baseline_CNN1D_training.json` | 8,454 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/baseline_MLP_training.json` | 7,393 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/baseline_ResidualMLP_training.json` | 8,636 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/bootstrap.json` | 358 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/results/browser_parity.json` | 2,703 | `json` (array, len=18) |
| `submission/.build/portable-test/submission/results/dataset_audit.json` | 2,681 | `json` (object, 17 keys) |
| `submission/.build/portable-test/submission/results/deployment.json` | 414 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/results/intake_CNN1D_training.json` | 10,764 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/intake_MLP_training.json` | 6,347 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/intake_ResidualMLP_training.json` | 6,333 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/legacy_artifact_audit.json` | 3,069 | `json` (array, len=6) |
| `submission/.build/portable-test/submission/results/metrics.csv` | 22,645 | `csv` (128 rows x 19 cols) |
| `submission/.build/portable-test/submission/results/metrics.json` | 64,461 | `json` (array, len=128) |
| `submission/.build/portable-test/submission/results/no_amount_CNN1D_training.json` | 5,137 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/no_amount_MLP_training.json` | 3,069 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/no_amount_ResidualMLP_training.json` | 4,588 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/package_manifest.json` | 30,527 | `json` (object, 2 keys) |
| `submission/.build/portable-test/submission/results/predictions.csv` | 2,234,872 | `csv` (43184 rows x 6 cols) |
| `submission/.build/portable-test/submission/results/registry.json` | 4,641 | `json` (array, len=32) |
| `submission/.build/portable-test/submission/results/run_manifest.json` | 804 | `json` (object, 9 keys) |
| `submission/.build/portable-test/submission/results/selection.json` | 245 | `json` (object, 6 keys) |
| `submission/.build/portable-test/submission/results/temporal_CNN1D_training.json` | 4,681 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/temporal_MLP_training.json` | 4,336 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/temporal_ResidualMLP_training.json` | 4,676 | `json` (object, 4 keys) |
| `submission/.build/portable-test/submission/results/verification.json` | 3,644 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/scripts/build_documents.py` | 46,060 | `py` (282L, 0 class, 17 fn) |
| `submission/.build/portable-test/submission/scripts/build_presentation.mjs` | 15,798 | `js/ts` (192L, 0 exports, 0 routes) |
| `submission/.build/portable-test/submission/scripts/check_browser.mjs` | 1,408 | `js/ts` (21L, 0 exports, 0 routes) |
| `submission/.build/portable-test/submission/scripts/common.py` | 3,203 | `py` (63L, 0 class, 5 fn) |
| `submission/.build/portable-test/submission/scripts/evaluate_legacy.py` | 1,639 | `py` (31L, 0 class, 1 fn) |
| `submission/.build/portable-test/submission/scripts/export_browser.py` | 4,151 | `py` (62L, 0 class, 3 fn) |
| `submission/.build/portable-test/submission/scripts/make_figures.py` | 4,949 | `py` (58L, 0 class, 1 fn) |
| `submission/.build/portable-test/submission/scripts/package_submission.py` | 2,000 | `py` (36L, 0 class, 1 fn) |
| `submission/.build/portable-test/submission/scripts/render_word.ps1` | 1,027 | `ps1` (23L) |
| `submission/.build/portable-test/submission/scripts/run_pipeline.py` | 11,481 | `py` (161L, 0 class, 4 fn) |
| `submission/.build/portable-test/submission/scripts/serve.py` | 2,976 | `py` (62L, 2 class, 4 fn) |
| `submission/.build/portable-test/submission/scripts/verify.py` | 3,079 | `py` (48L, 0 class, 1 fn) |
| `submission/.build/portable-test/submission/website/engine.mjs` | 3,113 | `js/ts` (43L, 3 exports, 0 routes) |
| `submission/.build/portable-test/submission/website/.openai/hosting.json` | 106 | `json` (object, 2 keys) |
| `submission/.build/portable-test/submission/website/dist/app.mjs` | 7,206 | `js/ts` (34L, 0 exports, 0 routes) |
| `submission/.build/portable-test/submission/website/dist/engine.mjs` | 3,113 | `js/ts` (43L, 3 exports, 0 routes) |
| `submission/.build/portable-test/submission/website/dist/examples.json` | 759 | `json` (object, 2 keys) |
| `submission/.build/portable-test/submission/website/dist/index.html` | 8,563 | `html` (23L) |
| `submission/.build/portable-test/submission/website/dist/results.json` | 79,082 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/website/dist/style.css` | 7,032 | `css` (2L, 6 CSS vars) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_CNN1D.json` | 479,886 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_GradientBoosting.json` | 140,009 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_LogisticRegression.json` | 962 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_MLP.json` | 124,647 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_RandomForest.json` | 3,309,499 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_ResidualMLP.json` | 575,426 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_SVM.json` | 187,620 | `json` (object, 10 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_XGBoost.json` | 68,606 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/baseline_contract.json` | 1,239 | `json` (object, 5 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_CNN1D.json` | 463,345 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_GradientBoosting.json` | 140,007 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_LogisticRegression.json` | 943 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_MLP.json` | 122,583 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_RandomForest.json` | 3,968,862 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_ResidualMLP.json` | 573,750 | `json` (object, 7 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_SVM.json` | 212,212 | `json` (object, 10 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_XGBoost.json` | 69,297 | `json` (object, 8 keys) |
| `submission/.build/portable-test/submission/website/dist/models/intake_contract.json` | 1,174 | `json` (object, 5 keys) |
| `submission/.build/slides/slide-01.png` | 36,395 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-02.png` | 55,119 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-03.png` | 63,903 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-04.png` | 70,863 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-05.png` | 65,631 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-06.png` | 59,610 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-07.png` | 49,692 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-08.png` | 47,491 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-09.png` | 68,636 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-10.png` | 62,609 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-11.png` | 55,030 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-12.png` | 78,376 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-13.png` | 41,037 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-14.png` | 46,043 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-15.png` | 70,789 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-16.png` | 201,705 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-17.png` | 69,376 | `png` (1280x720 RGBA) |
| `submission/.build/slides/slide-18.png` | 61,997 | `png` (1280x720 RGBA) |

</details>
