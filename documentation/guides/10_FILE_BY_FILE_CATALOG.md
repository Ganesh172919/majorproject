# Complete File-by-File Technical Encyclopedia & Catalog

> **Single Consolidated Documentation Root:** ALL 143 Markdown files across the repository now reside exclusively under [`documentation/`](../README.md) (with all 89 directory `README.md` files organized in `documentation/readmes/`). For exhaustive symbol-, shape-, schema-, and byte-verified documentation covering every file in the project (`1,039` files total), consult [`documentation/file_reference/00_FILE_INDEX.md`](../file_reference/00_FILE_INDEX.md) and manuals `01`–`08`.

This catalog documents **every source code, script, model, configuration, and documentation file** in the repository. Each entry provides the file path, primary role, operational responsibilities, inputs, and outputs.

---

## 1. Project Root Files

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `README.md` | Master System Guide | High-level system documentation, multi-approach architectural diagrams, prerequisites, 3-terminal run instructions, and quick smoke tests. |
| `DECISIONS.md` | Architectural ADRs | Architectural Decision Records capturing the 13 fundamental team choices (folder ownership, PR-AUC metric selection, microservice boundaries, browser inference strategy). |
| `PROJECT_PROGRESS.md` | Milestones & Benchmarks | Historical tracking log recording verified evaluation metrics across classical and deep learning models, ground-truth validations, and author responsibilities. |
| `.env` | Environment Config | Root environment configuration defining service ports (`PORT=3000`), upstream microservice URLs (`ML_SERVICE_URL=http://127.0.0.1:8000`), and API keys. |
| `.gitignore` | Version Control Rules | Git ignore rules excluding virtual environments (`.venv/`), dependencies (`node_modules/`), compiled binaries, logs, and temporary caches. |
| `Health Insurance Fraud Claims.xlsx` | Benchmark Dataset | Source clinical claims spreadsheet (4,500 rows, 19 columns: 17 candidate inputs + `ClaimID` + `IsFraudulent`) containing patient demographics, financial amounts, and ground-truth fraud labels. |
| `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf` | Problem Statement | Academic problem description defining project goals, class imbalance challenges, and evaluation requirements. |
| `Mini_Project_2_Full_Low_Level_Technical_Specification.docx` | Low-Level Specification | Comprehensive technical specification document detailing clinical contexts, algorithmic parameters, and system requirements. |

---

## 2. Frontend Application (`frontend/`)

### Root Configuration & Entry Files
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `frontend/index.html` | HTML Entry Point | Root single-page application HTML template loading the Google Inter font stack and mounting `#root`. |
| `frontend/package-lock.json` | Dependency Lockfile | Exact npm transitive dependency tree lockfile for deterministic frontend builds. |
| `frontend/package.json` | Package Manifest | Declares project dependencies (`react`, `react-dom`, `lucide-react`, `vite`, `typescript`). |
| `frontend/vite.config.ts` | Bundler Config | Configures Vite development server on port 5173 and establishes proxy rules forwarding `/api` and `/agentic` to `localhost:3000`. |
| `frontend/tsconfig.json` | TypeScript Project | Master TypeScript compiler configuration. |
| `frontend/tsconfig.app.json` | TS App Settings | Compiler options for application code (JSX preserve, ESNext target, strict typing). |
| `frontend/tsconfig.node.json` | TS Node Settings | Compiler options for Vite configuration scripts. |
| `frontend/src/vite-env.d.ts` | Vite Client Types | Reference directive (`/// <reference types="vite/client" />`) enabling asset & env typings. |
| `frontend/src/main.tsx` | App Bootstrapper | Instantiates React 18 `createRoot` and mounts the top-level `<App />` component into `#root`. |
| `frontend/src/App.tsx` | Main Application Shell | Manages top navigation tab state (`home`, `classical`, `dl`, `agentic`), global header, and active page rendering. |
| `frontend/src/types.ts` | Data Contracts | TypeScript interfaces for `DLPredictionRequest`, `DLPredictionResponse`, `AgenticResponse`, `MLMetricsRow`, and `DLMetrics`. |

### Primary Pages (`frontend/src/pages/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `frontend/src/pages/HomePage.tsx` | Executive Dashboard | Platform overview displaying global metrics (4,500 claims, 6% fraud), approach cards, and interactive navigation triggers. |
| `frontend/src/pages/ClassicalMLPage.tsx` | Classical ML Console | Model selector for all 6 classical/tabular classifiers (including `DenseMLP`), clinical intake presets, `score_is_calibrated` pill, live prediction form, fraud risk gauge, and verified benchmark table. |
| `frontend/src/pages/DLPage.tsx` | Deep Learning Lab | Architecture selector for 5 neural models, clinical intake presets, live claim evaluation form, dynamic metrics banner, and Autoencoder anomaly guide. |
| `frontend/src/pages/AgenticPage.tsx` | Forensic Adjudication | Multi-agent orchestration view supporting both the 6-agent sequential pipeline (`POST /agentic/predict`) and Agent K 7-tool autonomous deep-dive (`POST /api/agentic/investigate`) with counterfactual checks and KNN similar claims. |
| `frontend/src/pages/DecisionPage.tsx` | Decision Intelligence | Tier-2 reasoning console supporting OpenRouter free models, Gemini, Groq, and local heuristics with live adjudication verdicts, XAI waterfall feature attribution, and simultaneous 6-model telemetry. |
| `frontend/src/pages/ResearchPage.tsx` | Academic & Viva Hub | Comprehensive academic deliverable center providing direct IEEE Paper PDF downloads, 61 viva-voce technical defenses, weekly project logbook, live 20-claim batch triage, and CMS-1500 hospital bill verification. |
| `frontend/src/pages/AuthPage.tsx` | Session & Audit Log | Cookie-backed user authentication console supporting student personas (`ganesh`, `jagadeshwar`, `varshith`), reviewer profiles, registration, and persistent evaluation audit history. |
| `frontend/src/components/ExecutionLog.tsx` | Live Telemetry Log | Shared `window.fetch` wrapper rendering live IST request timings, paths, and status codes while redacting bodies, queries, and credentials. |

### Agentic UI Components (`frontend/src/agentic/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `frontend/src/agentic/pages/AgenticDashboard.tsx` | Dashboard Wrapper | Layout container coordinating the claim input form, risk score gauge, and audit trail timeline. |
| `frontend/src/agentic/pages/ClaimInputForm.tsx` | Modular Claim Form | Standalone claim submission form with input validation and quick-fill presets. |
| `frontend/src/agentic/components/AgentCard.tsx` | Stage Execution Card | Displays individual agent stage status (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`) with dynamic spinners. |
| `frontend/src/agentic/components/AuditTrail.tsx` | Timeline Visualizer | Chronological vertical timeline rendering immutable decision timestamps, agent identifiers, and metadata. |
| `frontend/src/agentic/components/ChatBox.tsx` | Auditor Copilot | Conversational chat interface allowing adjusters to query clinical policies and explain risk flags. |
| `frontend/src/agentic/components/ScoreGauge.tsx` | Semi-Circular SVG Gauge | Mathematical SVG arc rendering fraud risk scores $[0.0, 1.0]$ with four risk tier color bands. |
| `frontend/src/agentic/data/agents.ts` | Agent Metadata | Static catalog defining agent names, roles, icons, and capabilities. |

### Shared Components & Libraries (`frontend/src/components/`, `frontend/src/lib/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `frontend/src/components/Icons.tsx` | SVG Icon Library | Inline SVG components (`ShieldIcon`, `SunIcon`, `MoonIcon`, `InboxIcon`, `ClipboardCheckIcon`, `GaugeIcon`, `SparklesIcon`, `ScaleIcon`, `ScrollTextIcon`, `ActivityIcon`, `ServerIcon`, `BotIcon`, `FlaskIcon`, `CheckCircleIcon`, `AlertTriangleIcon`, `AgentGlyph`, etc.). |
| `frontend/src/components/PipelinePreview.tsx` | Visual Flowchart | Interactive flowchart rendering the data transformation pipeline from intake to adjudication. |
| `frontend/src/components/ThemeToggle.tsx` | Dark/Light Switcher | Button toggle switching between dark and light UI themes. |
| `frontend/src/lib/api.ts` | HTTP API Client | Fetch wrapper with `AbortController` (20s timeout), typed error extraction, and endpoints for prediction and chat. |
| `frontend/src/lib/useApiHealth.ts` | Health Polling Hook | Custom hook periodically polling `/api/health` to monitor Node gateway and FastAPI service statuses. |
| `frontend/src/lib/useTheme.ts` | Theme State Hook | Custom hook synchronizing theme preferences with `localStorage`. |
| `frontend/src/lib/useScrollReveal.ts` | Animation Hook | IntersectionObserver hook applying smooth fade-in animations on scroll. |

### Design System & CSS Stylesheets (`frontend/src/styles/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `frontend/src/styles.css` | Global Consolidated CSS | Self-contained dark-theme stylesheet with Google Fonts (`Inter`, `JetBrains Mono`), tokens, and dashboard rules. |
| `frontend/src/styles/base.css` | CSS Variables & Reset | Defines color tokens (primary, surface, border, text), typography scales, and CSS resets. |
| `frontend/src/styles/layout.css` | Structural Layout | Styles header bar, navigation tabs, grid containers, and responsive shells. |
| `frontend/src/styles/forms.css` | Form Element Styles | Standardized styling for text inputs, number fields, select menus, and action buttons. |
| `frontend/src/styles/chat.css` | Copilot Chat Styles | Styles conversation bubbles, message avatars, timestamps, and input textboxes. |
| `frontend/src/styles/responsive.css` | Media Queries | Breakpoints adapting layouts for desktop, tablet, and mobile screens. |

---

## 3. Backend Gateway (`backend/node-api/`)

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `backend/node-api/package.json` | Node Manifest | Node.js project manifest (`express`, `cors`, `typescript`, `tsx`). |
| `backend/node-api/package-lock.json` | Dependency Lockfile | Pins exact resolved npm package versions for deterministic backend installations. |
| `backend/node-api/tsconfig.json` | TypeScript Config | Compiler settings for Node.js ES modules (`NodeNext` module resolution). |
| `backend/node-api/.env` | Gateway Environment | Port configurations and upstream microservice URL definitions. |
| `backend/node-api/src/env.ts` | Environment Preloader | `29`-line pre-import loader calling `process.loadEnvFile()` across `node-api/.env`, `Approch-1/.env`, and `.env`, exporting `loadedEnvFiles`. |
| `backend/node-api/src/server.ts` | Gateway Entry Point | `35`-line Express entrypoint: imports `env.ts` first, enforces `allowedOrigins` CORS (`5173`/`4173`) and `1mb` JSON limit, mounts routers, and listens on `127.0.0.1:3000`. |
| `backend/node-api/src/routes/health.ts` | Health Check Route | Exposes `GET /api/health`, returning `{ status: 'ok' }` (`200 OK`) for liveness monitoring. |
| `backend/node-api/src/routes/auth.ts` | Session Auth & History | `467`-line router & `requireAuth` guard: proxies `/api/auth/{demo,register,login,logout,me}`, `/api/auth/save-evaluation`, and `/api/claims/my-history` to `:8001` with `os.tmpdir()` `scrypt` + 12h HMAC-SHA256 `node_hf_session` fallback. |
| `backend/node-api/src/routes/ml.ts` | ML / DL Proxy Routes | `134`-line router: `requireAuth`-guarded `POST /api/dl/predict` and `POST /api/ml/predict` (incl. `DenseMLP`) to `:8000`; serves `/results/dl/all`, `/results/ml`, and stripped `/results/cross-paradigm`. |
| `backend/node-api/src/routes/chat.ts` | Copilot Chat Route | `221`-line 3-tier `POST /api/chat` (`:8001/api/chat` with `4xx` pass-through $\rightarrow$ OpenRouter `openrouter/free` / Gemini `gemini-3.5-flash-lite` $\rightarrow$ `buildOfflineConsensus` metric summary). |
| `backend/node-api/src/agentic/predict.ts` | Agentic Gateway Route | `181`-line `requireAuth`-guarded `POST /agentic/predict`, proxying `:8020/agentic/predict` (`4xx` pass-through, `served_by`) with 6-stage `evaluateClinicalRulesFallback` (`Approach-3-ClinicalRules-Fallback`). |
| `backend/node-api/src/shared/schemas.ts` | TypeScript Interfaces | Shared data contracts for `ClaimInput` and `AgentResponse`. |
| `backend/node-api/shared/schemas.ts` | Mirrored TS Interfaces | Identical 25-line root-level mirror of `src/shared/schemas.ts`. |
| `backend/node-api/src/{controllers,middleware,schemas,services}/.gitkeep` | Architecture Placeholders | 4 directory placeholders reserving future controller, middleware, runtime schema, and service layers. |

---

## 4. Machine Learning Microservice (`ml-service/`)

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `ml-service/requirements.txt` | Python Dependencies | Minimal dependencies (`fastapi`, `uvicorn`, `torch`, `scikit-learn`, `xgboost`, `joblib`, `pandas`). |
| `ml-service/README.md` | Service Guide | Overview of endpoints, running commands, and model inventory. |
| `ml-service/smoke_test.py` | Local Verification | Standalone verification script sending synthetic payloads to all classical and deep learning endpoints. |
| `ml-service/app/__init__.py` | App Package Marker | Marks `ml-service/app` as an importable Python package for Uvicorn. |
| `ml-service/app/main.py` | FastAPI Entry Point | Initializes FastAPI application and mounts health and prediction routers. |
| `ml-service/app/api/__init__.py` | API Package Marker | Package initializer for REST router modules (`health.py`, `predictions.py`). |
| `ml-service/app/api/health.py` | Service Health API | Exposes `GET /health` returning `{"status": "ok"}`. |
| `ml-service/app/api/predictions.py` | Prediction Endpoints | Exposes `POST /predict/ml`, `POST /predict/dl`, and `POST /predict` with query parameters for model selection. |
| `ml-service/app/schemas/__init__.py` | Schema Package Exports | Re-exports `ClaimInput` and `PredictionResponse` via `__all__`. |
| `ml-service/app/schemas/claims.py` | Pydantic Schemas | Defines `ClaimInput` (with `extra="forbid"`) and `PredictionResponse` data contracts. |
| `ml-service/app/services/__init__.py` | Services Package Marker | Package marker for `classical_service`, `dl_service`, and `mlp_service`. |
| `ml-service/app/services/classical_service.py` | Classical Serving Logic | Loads Ganesh's preprocessor and classical models (`RandomForest`, `XGBoost`, etc.) with in-memory LRU caching. |
| `ml-service/app/services/dl_service.py` | Deep Learning Serving Logic | Loads all 5 PyTorch models (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`) and executes `torch.inference_mode()` inference. |
| `ml-service/app/services/mlp_service.py` | Baseline MLP Service | Dedicated legacy inference service for the baseline MLP model. |

---

## 5. Approach 1: Classical ML & Adjudication Engine (`Approch-1/`)

### Core Modules (`Approch-1/src/`) & Configs
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approch-1/{.env,.env.example,.gitignore,requirements.txt}` | Environment & Dependencies | Local LLM secrets/redacted template, ignore patterns, and Approach 1 Python dependencies. |
| `Approch-1/{KEY_RESULTS.md,results.md}` | Historical Result Summaries | Preserved Oct 20, 2026 summary snapshots reproducing test metrics across 5 classical classifiers. |
| `Approch-1/src/__init__.py` & `src/models/__init__.py` | Package Markers | Python package initializers for core source and model wrapper submodules. |
| `Approch-1/src/config.py` | System Configuration | Defines dataset paths, hyperparameter dictionaries, OpenRouter/Groq API key pools, and logging targets. |
| `Approch-1/src/data_loader.py` | Data Ingestion | Loads `Health Insurance Fraud Claims.xlsx`, validates schema constraints, and handles missingness checks. |
| `Approch-1/src/preprocessor.py` | Feature Pipeline | Constructs scikit-learn `ColumnTransformer` (StandardScaler + OneHotEncoder) generating the 29-feature baseline contract. |
| `Approch-1/src/pipeline.py` | Pipeline Orchestrator | Executes 5-fold cross-validation, model training, threshold search, artifact serialization, and metrics export. |
| `Approch-1/src/evaluation.py` | Metrics & Diagnostics | Computes accuracy, precision, recall, F1, ROC-AUC, PR-AUC, Brier score, and generates confusion matrices. |
| `Approch-1/src/xai.py` | Explainable AI | Global validation permutation importance (`average_precision`) and local directional baseline-deviation attribution engine (`explain_single_claim`) with waterfall plots. |
| `Approch-1/src/decision_model.py` | LLM Adjudication Engine | Multi-provider resilient clinical reasoning cascade (OpenRouter (`openrouter/free`, `OPENROUTER_ALLOW_PAID=false`) $\rightarrow$ Groq $\rightarrow$ Google Gemini (`gemini-3.5-flash-lite`) $\rightarrow$ Fireworks $\rightarrow$ Heuristics) with key rotation (`25.0s`/`45.0s` budget). |
| `Approch-1/src/document_verifier.py` | Document Verifier | Structural and OCR verifier inspecting billing receipts for amount tampering, date mismatches, and invalid CPT codes. |
| `Approch-1/src/dossier_generator.py` | Dossier Compiler | Synthesizes patient records, model probabilities, XAI attributions, and clinical verdicts into an audit dossier. |
| `Approch-1/src/billing_pdf_generator.py` | Clinical Invoice Generator | Generates synthetic CMS-1500 billing statements for test validation. |
| `Approch-1/src/database.py` | SQLite Persistence | Relational schema and transactional CRUD operations for `claims_decision.db`. |
| `Approch-1/src/auth_and_chat.py` | Session Auth & Model Chat | FastAPI router (`571` lines, `27,378` B) providing **8** routes: `/api/auth/{register,login,logout,me,demo}`, `/api/claims/my-history`, `/api/benchmark/indian`, and multi-approach `/api/chat` persisted to `user_chat_logs`. |
| `Approch-1/src/indian_agentic_seeder.py` | Indian Cohort Seeder | Seeds 50 disjoint Indian clinical cases (`25` Legit / `25` Fraud), runs Approaches 1–4 (`run_four_stage_agentic_audit`), emits PDFs & `indian_agentic_benchmark.json`. |
| `Approch-1/src/agentic_engine.py` | Agentic 7-Tool Orchestrator | Implements intake suite evaluation, `k=5` historical KNN lookup, deterministic fraud rules, weighted multi-signal fusion (`FUSION_WEIGHTS`), counterfactual amount checks, and doc catalog access (`995` lines, `16` functions). |
| `Approch-1/src/logger.py` | Logging Subsystem | Configures rotating structured file and console loggers. |

### Models (`Approch-1/src/models/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approch-1/src/models/base_model.py` | Abstract Base Classifier | `BaseFraudClassifier` defining common fitting, predicting, threshold optimization, and cost evaluation interfaces. |
| `Approch-1/src/models/random_forest.py` | Random Forest Wrapper | 300-tree bagging ensemble with balanced class weights. |
| `Approch-1/src/models/xgboost_model.py` | XGBoost Wrapper | Extreme Gradient Boosting tree classifier with `scale_pos_weight`. |
| `Approch-1/src/models/gradient_boosting.py` | Histogram Boosting Wrapper | `HistGradientBoostingClassifier` with binning and class balancing. |
| `Approch-1/src/models/svm_model.py` | Support Vector Machine | RBF-kernel SVM classifier with decision function margin estimation. |
| `Approch-1/src/models/logistic_regression.py` | Logistic Regression Wrapper | L2-regularized logistic regression classifier. |
| `Approch-1/src/models/deep_learning.py` | Tabular Neural Model | Scikit-learn `MLPClassifier` wrapper (`FraudDenseMLP`, `128 -> 64 -> 32` hidden layers) for tabular evaluation. |

### Pipeline Scripts (`Approch-1/scripts/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approch-1/scripts/run_full_pipeline.py` | Master Runner | Runs end-to-end data loading, cross-validation, training, and evaluation. |
| `Approch-1/scripts/train_all_models.py` | Batch Model Trainer | Trains and serializes all 6 fitted classifiers (5 classical + `DenseMLP`) to `.joblib` files. |
| `Approch-1/scripts/seed_database.py` | Database Seeder | Populates `claims_decision.db` with historical claims and synthetic benchmarks. |
| `Approch-1/scripts/stress_test_concurrency.py` | Concurrency Tester | Multithreaded stress tester measuring p50, p95, p99 latencies and throughput under concurrent load. |
| `Approch-1/scripts/test_webapp_comprehensive.py` | Webapp Integration Test | Integration test suite verifying FastAPI webapp routes and clinical adjudication APIs. |
| `Approch-1/scripts/test_live_server.py` | Live Server Smoke Test | Diagnostic script verifying live HTTP server endpoints. |
| `Approch-1/scripts/test_openrouter.py` | API Key Tester | Diagnostic script verifying external OpenRouter API keys and models. |
| `Approch-1/scripts/comparison_plots.py` | Comparison Visualizer | Generates multi-model ROC, PR, and F1 comparison bar charts. |
| `Approch-1/scripts/eda_plots.py` | EDA Visualizer | Generates exploratory feature distributions, correlation heatmaps, and violin plots. |
| `Approch-1/scripts/error_analysis.py` | Boundary Error Analyzer | Diagnostic script analyzing False Positive and False Negative cases. |
| `Approch-1/scripts/generate_additional_visualizations.py` | Advanced Plots | Generates radar charts, calibration plots, and specialty heatmaps. |
| `Approch-1/scripts/generate_paper_pdf.py` | Paper Compiler | Compiles LaTeX IEEE research manuscript into PDF. |
| `Approch-1/scripts/generate_technical_report_pdf.py` | Report Compiler | Compiles comprehensive technical report into PDF. |
| `Approch-1/scripts/preprocess.py` | Legacy Preprocessing CLI | Builds 70/15/15 stratified splits and saves `preprocessor.joblib` (retains historical `project/` path reference). |
| `Approch-1/scripts/create_notebooks.py` | Notebook Generator | Generates and executes `7` Jupyter notebooks (`01`–`07`, covering dataset/EDA, preprocessing, `LogisticRegression`, `RandomForest`, `XGBoost`, `HistGradientBoosting`, `DenseMLP`, and 4-paradigm evaluation). |
| `Approch-1/scripts/cross_paradigm_validation.py` | Cross-Paradigm Validator | Executes schema/boundary/metadata-invariance tests and evaluates `heldout_675` (`40` fraud) and `balanced_100` cohorts across `13` outputs (`6` ML + `5` DL + `AgentK` + `DecisionRules`), writing `evaluation/cross_paradigm_validation.json`, CSVs, and figure exports (`414` lines). |
| `Approch-1/scripts/test_auth_and_chat.py` | Auth & Chat API Test Suite | FastAPI `TestClient` suite (`13` tests, `0` failures, `0` live provider requests) verifying registration/login cookie flags (`Secure`/`HttpOnly`), field filtering, `my-history`, invalid chat rejection, and sync routes (`140` lines). |
| `Approch-1/scripts/verify_notebooks.py` | Notebook Cell Executor | Sequentially runs plain Python cells across `notebooks/0[1-7]_*.ipynb`, logs results to `logs/notebook_execution.log`, and writes `evaluation/notebook_execution.json` (`passed == 7`, `69` lines). |
| `Approch-1/paper/generate_paper_figures.py` | Paper Figure Renderer | Generates 19 publication-grade PNG charts under `Approch-1/paper/figures/`. |

### Webapp, HTML Snapshots, Docs, Notebooks, Data, Models & Database (`Approch-1/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approch-1/webapp/app.py` | Clinical Adjudication Portal | FastAPI + Uvicorn web server (`1,290` lines, `54,802` B) hosting the clinical adjudication portal (`:8001`, `41` routes via `33` + `8` in `auth_and_chat_router`), batch triage, billing PDF verifier, and dossier downloader. |
| `Approch-1/webapp/templates/index.html` | Portal HTML Interface | Jinja2 + offline Tailwind/Chart.js template (`253,825` B, `3,490` lines) + [`static/research.js`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/research.js) with auth modals, `150 Bills (50 Indian Agentic)` explorer, and "Talk with All Models" chat UI. |
| `Approch-1/webapp/static/{source.css,app.css,research.js,vendor/*}` | Offline Static Portal Bundle | Zero-CDN local UI assets: `source.css` (`445` B), compiled Tailwind `app.css` (`41,447` B), `research.js` (`12,476` B), `approaches.svg`, `project-mark.svg`, `vendor/chart.umd.js` (`206,279` B), `vendor/fontawesome.css` (`101,973` B), and `vendor/webfonts/*.woff2`. |
| `Approch-1/docs/full_documentation.html` | Historical HTML Report | Preserved 267-line static HTML documentation snapshot with notice banner (Website 5). |
| `Approch-1/docs/archify/interactive.html` | Archify Interactive Studio | Preserved 460-line (`28,383` B) interactive HTML/SVG architecture diagram explorer (Website 6). |
| `Approch-1/docs/{01..07_*.md,images/*.png}` | Legacy Docs & Diagrams | Preserved initial Markdown docs and 5 PNG architecture illustrations (`architecture_*.png`, `explainable_reasoning_layer.png`). |
| `Approch-1/documentation/*` | Maintained Approach 1 Docs | Maintained guides (`01`–`08`), `APPROACH_1_TECHNICAL_REPORT.pdf`, and `RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md`. |
| `Approch-1/paper/ieee_paper.tex` | LaTeX Research Manuscript | Formal IEEE Transactions style research paper source. |
| `Approch-1/paper/IEEE_RESEARCH_PAPER.{md,pdf}` | Research Manuscript & PDF | Markdown draft, compiled `IEEE_RESEARCH_PAPER.pdf`, `references.bib`, and 19 PNGs in `paper/figures/`. |
| `Approch-1/notebooks/*.ipynb` (12 files) | Interactive Experimentation | `01_LogisticRegression.ipynb`–`07_Master_Benchmark_and_XAI.ipynb` plus 5 generated estimator notebooks. |
| `Approch-1/data/{raw,processed}/*` (`15` data files + `3` `README.md`) | Raw & Split Contract Data | Source `.xlsx` workbook (`886,099` B), `preprocessor.joblib`, `feature_names.txt` (`29` cols), and `X/y_{train,val,test}.{csv,npy}`. |
| `Approch-1/models/*.joblib` (6 files) | Serialized Estimators | `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP.joblib`. |
| `Approch-1/logs/*` (`6` log/JSON files + `README.md`) | Pipeline & Server Logs | `claims_adjudication.log` (`212,531` B), `pipeline.log` (`96,171` B), `pipeline_run_20260913-*.log`, `training_metrics.json`, `webapp.log` (`92,449` B). |
| `Approch-1/evaluation/*` (`54` total files) | Benchmarks & Plots | `best_model.txt`, `model_results.{csv,json}`, `benchmark_comparison.json`, `indian_agentic_benchmark.json`, `concurrency_stress_test_results.json`, `cross_validation_results.json`, `result_analysis.{md,txt}`, `33` eval PNGs, `10` PNGs in `eda_plots/`, and `2` `README.md`. |
| `Approch-1/database/claims_decision.db` | SQLite Database | Embedded database (`1,093,632` B) storing personas & auth hashes (`users`), claims (`100` core + `50` Indian Agentic), model evaluations, `adjudication_audits`, and `user_chat_logs`. |
| `Approch-1/database/benchmark_bills/*.pdf` (`100` core) & `extra_cohort/*.pdf` (`50` Indian) | Synthetic Invoices | `100` `BILL_BENCH-<uuid>.pdf` in `database/benchmark_bills/` + `50` `BILL_IND-AG-*.pdf` CMS-1500/Indian medical bills in `database/benchmark_bills/extra_cohort/` plus sample ReportLab dossier in `database/dossiers/`. |

---

## 6. Approach 2: Deep Learning (`Approch-2-DL/`)

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approch-2-DL/README.md` | Approach 2 Guide | Deep learning architectures guide, training instructions, and metric tables. |
| `Approch-2-DL/requirements.txt` | DL Dependencies | PyTorch, scikit-learn, joblib, and pandas dependency definitions. |
| `Approch-2-DL/scripts/dl_common.py` | Core PyTorch Library | `FraudDataset`, baseline `MLP` (`4,033` params), frozen-contract loader (`load_frozen_contract()`), `calculate_metrics()`, and `predict_probabilities()` under `torch.inference_mode()`. |
| `Approch-2-DL/scripts/submission_models.py` | Neural Topologies | Architectures for `ResidualMLP` (`18,625` params, skip connections) and `CNN1D` (`15,345` params, 1D convolutions). |
| `Approch-2-DL/scripts/dl_advanced_models.py` | Advanced Architectures | Implementations of `TabTransformer` (`84,993` params, self-attention) and `Autoencoder` (`2,599` params, `29 -> 32 -> 10 -> 32 -> 29` anomaly detector). |
| `Approch-2-DL/scripts/train_mlp.py` | MLP Training Pipeline | Dedicated training script for the baseline `MLP` model on the frozen 29-feature contract. |
| `Approch-2-DL/scripts/train_advanced.py` | Advanced Trainer | Trains `TabTransformer` (supervised) and `Autoencoder` (unsupervised on legitimate claims, validation threshold `0.1286`). |
| `Approch-2-DL/scripts/train_supervised.py` | Supervised Trainer | Training runner for `ResidualMLP` and `CNN1D` supervised architectures. |
| `Approch-2-DL/scripts/evaluate_mlp.py` | MLP Diagnostics | Generates test confusion matrices, ROC curves, PR curves, and loss history charts. |
| `Approch-2-DL/models/*/*_best.pt` (5 files) | PyTorch Checkpoints | Saved weights for `mlp` (`4,033`p), `residualmlp` (`18,625`p), `cnn1d` (`15,345`p), `tabtransformer` (`84,993`p), `autoencoder` (`2,599`p). |
| `Approch-2-DL/results/*.json` & `processed/*` | Metrics & Contract Tensors | `{mlp,residualmlp,cnn1d,tabtransformer,autoencoder}_metrics.json`, `mlp_metrics.csv`, `inference_smoke_test.json`, `contract_metadata.json`, `feature_names.txt`, and 6 `.npy` splits. |
| `Approch-2-DL/logs/{mlp_training_summary,training_history}.json` | Training Logs | Baseline MLP epoch timing (`4.43s`), best validation PR-AUC (`0.9782`), and full epoch trace. |
| `Approch-2-DL/evaluation/*.png` (4 plots) | Diagnostic Charts | `mlp_confusion_matrix.png`, `mlp_pr_curve.png`, `mlp_roc_curve.png`, `mlp_training_history.png`. |

---

## 7. Approach 3: Agentic AI (`Approach-3-Agentic-AI/`)

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `Approach-3-Agentic-AI/run_agentic.py` | Standalone Uvicorn Runner | Launches standalone FastAPI service (`11` lines) using `AGENTIC_HOST` (`"127.0.0.1"`) and `AGENTIC_PORT` (`"8020"`), logging the bounded 500-entry audit notice. |
| `Approach-3-Agentic-AI/requirements.txt` | Agent Dependencies | Minimal dependency manifest (`fastapi`, `uvicorn`, `pydantic`). |
| `Approach-3-Agentic-AI/docs/README.md` | Integration Guide | Architecture overview and integration specifications for Approach 3. |
| `Approach-3-Agentic-AI/app/main.py` | FastAPI Application | (`35` lines, `version="0.2.0"`) Enforces restricted CORS (`5173`/`3000`), non-echoing HTTP `422` `validation_error` handler, `/agentic` router, and `GET /health` (`"agents": 6`). |
| `Approach-3-Agentic-AI/app/api/predict.py` | Agentic Pipeline Router | (`188` lines) Defines `ClaimInput(extra="allow", populate_by_name=True)`, `AgentResponse` (`model_name="Approach3-RuleAgentChain"`, `feature_count=6`, `agent_id=f"agent-chain-{audit_id}"`), `_evaluate_clinical_rules()`, and 6-agent `audit_trail` (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`, per-step `latency_ms`, `completed_with_warnings`, `review_route`, `requires_human_review`). |
| `Approach-3-Agentic-AI/app/services/xai_service.py` | Feature Attribution Logic | (`80` lines) `XAIExplainer.explain_prediction` computes exact additive rule attribution (`BASE_SCORE=0.05`, `SEVERITY_WEIGHT`, `SCORE_CAP=0.96`, `RULE_FEATURES`, proportional cap `scale`) + bounded `deque(maxlen=500)` `audit_log` with `time.time_ns()` 12-char SHA-256 `id` values. |
| `Approach-3-Agentic-AI/documentation/README.md` | Agentic Architecture Guide | Documents the standalone `:8020` service, 7-tool orchestrator in `Approch-1/src/agentic_engine.py`, 6 clinical rules, and cohort benchmark artifacts (`3,839` B, `44` lines). |
| `Approach-3-Agentic-AI/evaluation/README.md` | Agentic Cohort Evaluation Guide | Summarizes `n=50` Indian clinical cohort, `n=100` Mock cohort, and standalone `TestClient` snake/Pascal results (`2,186` B). |
| `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json` | Cohort Evaluation Metrics | Machine-readable JSON cohort summary across Indian (`n=50`) and Mock (`n=100`) agentic runs (`1,760` B, `54` lines). |
| `Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png` | Cohort Summary Figure | Visualization of Approach 3 risk score distribution and Tier-2 triage outcomes (`180,474` B). |

---

## 8. Standalone Submission Package (`submission/`)

### Execution Scripts & Exporters (`submission/scripts/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `submission/START_DEMO.ps1` | One-Click Demo | PowerShell launcher starting the unified `:8001` Clinical Portal by default (`-IncludeLegacyStack` prints optional `:8000/:3000/:5173` commands); run `python submission/scripts/serve.py` for `:8080`. |
| `submission/{.gitignore,requirements.txt,requirements-lock.txt}` | Package & Git Metadata | Excludes `.build/` intermediates; lists direct and 48 pinned package dependencies (`torch==2.14.1+cpu`, `fastapi==0.152.0`). |
| `submission/README.md` | Submission Guide | Overview of submission deliverables, experimental regimes, and file manifests. |
| `submission/scripts/serve.py` | Demonstration Web Server | Lightweight Python server serving browser laboratory assets and optional prediction API. |
| `submission/scripts/run_pipeline.py` | Master Pipeline Runner | Recomputes all 8 models across all 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`). |
| `submission/scripts/export_browser.py` | Browser Model Exporter | Translates fitted `.joblib` and `.pt` models into browser JSON weights in `website/dist/models/`. |
| `submission/scripts/check_browser.mjs` | Numerical Parity Verifier | Node script verifying that browser JS predictions match Python outputs within $10^{-5}$ tolerance. |
| `submission/scripts/build_presentation.mjs` | PowerPoint Deck Builder | Compiles the 18-slide `Presentation.pptx` using `pptxgenjs`. |
| `submission/scripts/build_all_approaches_ppt.py` | Unified 4-Approach Deck Builder | `688`-line (`37,144` B) `python-pptx` script compiling the unified 18-slide `Presentation.pptx` across Approaches 1–4. |
| `submission/scripts/build_documents.py` | Report & Paper Builder | Generates Word `.docx` technical specifications and reports using `python-docx`. |
| `submission/scripts/make_figures.py` | Publication Figures | Generates high-resolution PNG charts (`ap_comparison.png`, `confusion_matrix.png`, etc.). |
| `submission/scripts/package_submission.py` | Archive Builder | Packages all submission deliverables into `Submission_Package.zip`. |
| `submission/scripts/verify.py` | Artifact Integrity Auditor | Audits file sizes, hashes, and schema conformance across all exported artifacts. |
| `submission/scripts/common.py` | Shared Utilities | Common data loading, metric computation, and threshold selection utilities. |
| `submission/scripts/evaluate_legacy.py` | Historical Artifact Evaluator | Validates backward compatibility against historical model artifacts. |
| `submission/scripts/render_word.ps1` | Word COM PDF Renderer | PowerShell automation rendering `Project_Report.docx` and `Research_Paper.docx` via Word COM to PDF & preview PNGs. |

### In-Browser Inference Website, Checkpoints, Data & Deliverables (`submission/`)
| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `submission/website/engine.mjs` & `dist/engine.mjs` | Pure JS Inference Engine | Identical ES module copies implementing parameter-level inference in pure JavaScript (`linear`, `forest`, `svm`, `hist`, `xgboost`, `MLP`, `ResidualMLP`, `CNN1D`). |
| `submission/website/dist/index.html` | Browser Lab GUI | Zero-dependency single-page application GUI for testing models and experimental regimes in the browser. |
| `submission/website/dist/app.mjs` | Browser Application Logic | UI event handling, regime loading, and chart rendering for the browser laboratory. |
| `submission/website/dist/style.css` | Browser Lab Styles | Clean, responsive styles for the standalone browser laboratory. |
| `submission/website/dist/examples.json` | Synthetic Test Claims | Pre-packaged clinical claim examples for instant one-click browser evaluation. |
| `submission/website/dist/results.json` | Pre-Computed Metrics | Consolidated empirical metrics across all 4 regimes displayed in the browser GUI. |
| `submission/website/.openai/hosting.json` | Static Hosting Manifest | Deployment configuration metadata pointing to `website/dist/` for static web hosting. |
| `submission/website/dist/models/*.json` (18 files) | Exported Browser Weights | 9 `baseline_*` and 9 `intake_*` contract/model JSON files loaded dynamically by `app.mjs`. |
| `submission/data/*` (28 files) | 4-Regime Split Tensors | `{baseline,intake,no_amount,temporal}_split_manifest.csv` and corresponding `{X,y}_{train,val,test}.npy`. |
| `submission/models/*/*` (40 files) | 4-Regime Model Artifacts | `contract.json`, `preprocessor.joblib`, 5 `.joblib` classical models, and 3 `.pt` PyTorch weights per regime. |
| `submission/results/*` (26 files) | Metrics & Audit Logs | `metrics.{csv,json}`, `predictions.csv`, 11 audit/bootstrap/parity/manifest JSONs, and 12 `*_training.json` neural curves. |
| `submission/figures/*.png` (25 files) | Publication Figures | Benchmark plots (`ap_comparison`, `confusion_matrix`, `neural_training`, `selected_curves`, `sensitivity`, `website_demo`, etc.). |
| `submission/deliverables/*` | Final Submission Outputs | `Presentation.pptx`, `Project_Report.docx`, `Research_Paper.docx`, `TECHNICAL_REPORT.pdf`, `IEEE_RESEARCH_PAPER.pdf`, `Submission_Package.zip`. |

---

## 9. Master Documentation Suite (`docs/`)

| File Path | Primary Role | Technical & Operational Responsibilities |
|---|---|---|
| `docs/README.md` | Master Index | Compendium entry page indexing all 11 guides, all 8 file encyclopedias (`FILES_*`), all 6 web interfaces, and verified KPI benchmarks. |
| `docs/index.html` | Interactive Docs Website (Website 4) | Dark-mode searchable HTML/JS hub (`filterNav()`) surfacing system architecture, models, regimes, and file specs. |
| `docs/01_SYSTEM_ARCHITECTURE.md` – `docs/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md` | Engineering & Operations Guides | Deep architecture, dataset contracts, Approaches 1–3, Express gateway, React SPA, FastAPI microservice, submission laboratory, full file catalog, and operations runbook. |
| `docs/FILES_ROOT_AND_DOCS.md` | Root & Docs Encyclopedia | Deep production & research file specification for all `8` root artifacts (`README.md`, `DECISIONS.md`, `PROJECT_PROGRESS.md`, `.env`, `.gitignore`, `.xlsx`, `.pdf`, `.docx`) and all `21` files inside `docs/`. |
| `docs/FILES_{FRONTEND,BACKEND,ML_SERVICE,APPROACH_1,APPROACH_2,APPROACH_3,SUBMISSION}.md` | Per-Module Encyclopedias | Granular symbol-level file specifications across every directory in `frontend/`, `backend/node-api/`, `ml-service/`, `Approch-1/`, `Approch-2-DL/`, `Approach-3-Agentic-AI/`, and `submission/`. |

**Evidence:** `docs/README.md`, `docs/FILES_ROOT_AND_DOCS.md`, `backend/node-api/src/server.ts`, `ml-service/app/main.py`, `Approach-3-Agentic-AI/app/main.py`, `Approch-1/webapp/app.py`, `submission/scripts/build_documents.py`.

---

## 10. Verified Disk Audit Addenda & Consolidated Deep File References

All historical rows above are preserved verbatim. The audited workspace state reflects these verified updates:

1. **Unified Non-README Markdown Consolidation (`44` moved + `10` new = `54` `.md` files under `documentation/`, plus `88` in-place directory `README.md` files):** Every non-`README.md` repository Markdown document now lives in `documentation/` ([`00_FILE_INDEX.md`](../file_reference/00_FILE_INDEX.md) Part I gives the exact old→new crosswalk, and Part II lists all `88` in-place `README.md` files + `896` non-`.md` files).
2. **Exact Verified Counts on Disk:**
   - **Approch-1:** `19` scripts under `Approch-1/scripts/`, `18` unit tests in `test_auth_and_chat.py` (`evaluation/auth_chat_validation.json`), `23` PNG figures in `Approch-1/paper/figures/`, `65` non-`.md` files in `Approch-1/evaluation/`, `152` non-`.md` files in `Approch-1/database/`, `11` non-`.md` files in `Approch-1/logs/`, and `355` non-`.md` files across `Approch-1/`.
   - **Submission (`submission/`):** `27` PNGs in `submission/figures/`, `170` active non-`.md` files + `244` `.build/` non-`.md` intermediates (`414` total non-`.md` files).
   - **Root History:** `DECISIONS.md` is absent from disk, and `Mini_Project_2_Full_Low_Level_Technical_Specification.docx` is recorded as deleted (`D`) in git status.
3. **Sub-Manual Navigation:**
   [`00_FILE_INDEX.md`](../file_reference/00_FILE_INDEX.md) · [`01_ROOT_AND_DOCS_FILES.md`](../file_reference/01_ROOT_AND_DOCS_FILES.md) · [`02_APPROACH_1_FILES.md`](../file_reference/02_APPROACH_1_FILES.md) · [`03_APPROACH_2_FILES.md`](../file_reference/03_APPROACH_2_FILES.md) · [`04_APPROACH_3_FILES.md`](../file_reference/04_APPROACH_3_FILES.md) · [`05_BACKEND_FILES.md`](../file_reference/05_BACKEND_FILES.md) · [`06_FRONTEND_FILES.md`](../file_reference/06_FRONTEND_FILES.md) · [`07_ML_SERVICE_FILES.md`](../file_reference/07_ML_SERVICE_FILES.md) · [`08_SUBMISSION_FILES.md`](../file_reference/08_SUBMISSION_FILES.md)

