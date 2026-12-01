# Root Workspace & Documentation Compendium File-by-File Specification (`/`, `docs/`)

> **Directory Scopes:** Project Root (`c:\Users\RAVIPRAKASH\mini-project\`) and Master Documentation Suite (`docs/`)  
> **Coverage:** All `8` Root-level workspace files + all `21` files under `docs/` (`README.md`, interactive portal `index.html`, architectural guides `01`–`11`, and deep file encyclopedias `FILES_*`).

---

## 1. Project Root Workspace Files (`c:\Users\RAVIPRAKASH\mini-project\`)

### [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/README.md)
- **File Metrics & Format:** `8,075` bytes, `184` lines, GitHub-flavored Markdown.
- **Production Role:** Top-level developer onboarding manual defining the 3-tier runtime pipeline (`frontend` `:5173` $\rightarrow$ `backend/node-api` `:3000` $\rightarrow$ `ml-service` `:8000`), prerequisites (Python `3.15` runtime compatibility, Node.js `18+`), three-terminal launch sequence, PowerShell end-to-end API smoke test script, API summary matrix, and production build verification commands (`npm run build` for frontend and backend).
- **Research Role:** Summarizes supported paradigms (6 Classical ML/tabular classifiers incl. `DenseMLP` under Approach 1, 4 supervised + 1 unsupervised `Autoencoder` under Approach 2 with its fitted 95th-percentile threshold `0.1286`, and the `v0.2.0` 6-agent / 6-rule Approach 3 Agentic pipeline — `11` learned checkpoints total) and links directly to the complete [`docs/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/docs/README.md) compendium.
- **Key Interfaces / Verification:** Exercises `GET /health` (`:8000`), `GET /api/health` (`:3000`), `POST /api/ml/predict`, `POST /api/dl/predict`, `GET /api/results/{ml,dl/all}`, and `POST /agentic/predict`.

### `DECISIONS.md` *(removed from working tree; preserved in git `HEAD`)*
- **File Metrics & Format:** `1,507` bytes, `15` lines, numbered Architectural Decision Record (ADR) log.
- **Production & Research Role:** Encodes the **13 binding architectural contracts** governing component ownership, isolation boundaries, and evaluation methodology across the repository:
  1. `Approch-1/` ownership (J. Ganesh) — untouched by Deep Learning modifications.
  2. Deep Learning isolation under `Approch-2-DL/` with dedicated virtual environment `.venv` (Decision 3).
  3. Baseline Deep Learning (Decision 4–5: starts with `MLP`) shares the frozen **29-feature preprocessing contract** (`preprocessor.joblib`) read-only via `ml-service` while checkpoints stay in `Approch-2-DL/` (Decision 9).
  4. **PR-AUC** selected as primary comparison metric due to ~`6%` positive fraud prevalence (Decision 6).
  5. Planned 3-tier runtime topology (`React` $\rightarrow$ `Node.js` $\rightarrow$ `FastAPI`, Decision 7) alongside separate Agentic AI ownership under `Approach-3-Agentic-AI/` (Varshith, Decision 8).
  6. `ml-service` outputs an uncalibrated `fraud_score` rather than calibrated posterior probabilities (Decision 10).
  7. Standalone `submission/` package isolation (Decisions 11–13): 5 classical + 3 neural models, `Cluster`-free intake contract with validation AP/F1 model selection, browser-side JS inference exported from fitted weights alongside an independent local FastAPI endpoint (`serve.py` `:8080`), and `START_DEMO.ps1` launching `:8001` (`-IncludeLegacyStack` prints optional `:8000/:3000/:5173`).

### [`PROJECT_PROGRESS.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/root/PROJECT_PROGRESS.md)
- **File Metrics & Format:** `12,951` bytes, `198` lines, milestone ledger and empirical verification log.
- **Production Role:** Tracks build verification (`vite build` and `tsc` zero-error compilation), verified REST endpoint inventory (`frontend` `:5173`, `node-api` `:3000`, `ml-service` `:8000`, Approach 1 portal `:8001`, standalone demo), and uncommitted git working tree evolution. Also records packaging metrics for `submission/deliverables/Submission_Package.zip` (`193` files, `17,424,693` bytes, SHA-256 `45315006fc750432d4e530a26bbadd308728dcba8f35271a2ea252c5cb8b93cf` in historical Oct 2026 capture).
- **Research Role:** Preserves exact team credits (`J. Ganesh`, `B. Varshith`, `M. Jagadeshwar`), reference-document immutability rules, complete held-out test metrics across 5 Classical ML (`6` including `DenseMLP` in updated `model_results.json`) and 5 Deep Learning models, the research diagnosis explaining why the unsupervised `Autoencoder` fails (`2.99%` F1, `5.23%` PR-AUC at threshold `0.1286`), and two ground-truth live proxy spot checks (`X_test.csv` legitimate `Index 2` vs fraudulent `Index 0`), plus a November 2026 verification addendum.

### [`.env`](file:///c:/Users/RAVIPRAKASH/mini-project/.env)
- **File Metrics & Format:** `3,827` bytes, `49` lines, dotenv key-value runtime configuration (excluded from Git via `.gitignore`).
- **Production Role:** Supplies multi-provider LLM credentials, base URLs, database target, and webapp server settings across 6 logical sections (variable names only; values redacted):
  1. **OpenRouter Pool:** `OPENROUTER_API_KEY`, `OPENROUTER_FALLBACK_KEY`, `OPENROUTER_KEY_POOL`, `OPENROUTER_MODEL`, `OPENROUTER_FALLBACK_MODEL`, `OPENROUTER_BASE_URL`
  2. **Groq Pool:** `GROQ_API_KEY`, `GROQ_KEY_POOL`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `GROQ_BASE_URL`
  3. **Google Gemini:** `GEMINI_API_KEY`, `GEMINI_KEY_POOL`, `GEMINI_OAUTH_TOKEN`, `GEMINI_MODEL`
  4. **Fireworks AI:** `FIREWORKS_API_KEY`, `FIREWORKS_KEY_POOL`, `FIREWORKS_MODEL`, `FIREWORKS_BASE_URL`
  5. **Secondary Cloud Providers:** `XAI_API_KEY`, `TOGETHER_API_KEY`
  6. **Database & Portal Runtime:** `DATABASE_PATH`, `WEBAPP_HOST`, `WEBAPP_PORT`, `WEBAPP_DEBUG`
- **Security Contract:** Never committed to version control, never echoed into logs or client bundles, and mirrored without secrets via [`Approch-1/.env.example`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/.env.example).

### [`.gitignore`](file:///c:/Users/RAVIPRAKASH/mini-project/.gitignore)
- **File Metrics & Format:** `611` bytes, `54` lines, Git exclusion ruleset.
- **Production Role:** Prevents leakage of secrets and bloated build artifacts by ignoring Python virtualenvs (`.venv/`, `venv/`, `env/`), bytecode (`__pycache__/`, `*.py[cod]`, `*$py.class`), Jupyter checkpoints (`.ipynb_checkpoints/`), dotenv secrets (`.env`, `.env.*` while explicitly whitelisting `!.env.example`), IDE/OS metadata (`.vscode/`, `.idea/`, `.DS_Store`, `Thumbs.db`), lint/test caches (`.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`), runtime logs (`*.log`), temporary files (`*.tmp`, `*.temp`), Python distribution trees (`build/`, `dist/`, `*.egg-info/`), Node packages (`node_modules/`, `.next/`, `coverage/`), and standalone submission build artifacts (`.submission-venv/`, `submission/.build/`, `.chart-data-*/`).

### [`Health Insurance Fraud Claims.xlsx`](file:///c:/Users/RAVIPRAKASH/mini-project/Health Insurance Fraud Claims.xlsx)
- **File Metrics & Format:** `886,099` bytes, immutable master Microsoft Excel dataset workbook.
- **Research Role:** Primary empirical benchmark corpus containing `4,500` health insurance claims described by `17` raw columns (`ClaimID`, patient demographics, income, provider specialty, claim type, submission method, billed amount, claim date, cohort `Cluster`, post-adjudication status fields, and binary `ClaimLegitimacy` target at ~`6.0%` fraud prevalence).
- **Integrity Rule:** Treated strictly read-only across all training, ablation, seeding, and submission pipelines; synchronized copies exist inside `Approch-1/data/raw/` and are documented in [`02_DATASET_AND_FEATURE_ENGINEERING.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md).

### [`Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf`](file:///c:/Users/RAVIPRAKASH/mini-project/Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf)
- **File Metrics & Format:** `6,672` bytes, immutable academic problem charter PDF.
- **Research Role:** Defines the institutional Mini-Project 2 scope, multi-paradigm comparative goals (Classical ML vs Deep Learning vs Agentic AI), severe class-imbalance focus, and explainability mandate. Preserved unmodified per [`PROJECT_PROGRESS.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/root/PROJECT_PROGRESS.md).

### `Mini_Project_2_Full_Low_Level_Technical_Specification.docx` *(removed from working tree; preserved in git `HEAD`)*
- **File Metrics & Format:** `76,208` bytes, immutable Word technical specification document.
- **Production & Research Role:** Captures the low-level engineering blueprint covering clinical domain constraints, tabular feature schemas, API wire contracts, and algorithmic hyperparameters used to design Approaches 1–3. Preserved unmodified as an authoritative specification reference.

---

## 2. Master Documentation Directory (`docs/` — `21` Files)

### Portal Entrypoints
| File Path | Role & Stack | Technical Coverage |
|---|---|---|
| [`docs/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/docs/README.md) | Master Documentation Index (`163` lines) | Navigation hub uniting all 11 architectural guides, 8 per-file specifications (`FILES_*.md`), executive problem summary, **All 6 Websites** matrix, cross-paradigm Mermaid diagram, and verified benchmark KPIs. |
| [`docs/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/docs/index.html) | Interactive Docs Website (**Website 4**, HTML5 + CSS3 + JS) | Self-contained dark-mode SPA (`--bg-base: #0B0F19`, responsive sidebar with real-time `filterNav()` search box) surfacing platform overview, architecture, dataset tables, Classical/DL/Agentic benchmarks, 6 web portals, API gateway, ML service, submission lab, and deep file specs. |

### Architectural & Engineering Guides (`docs/01_*.md` – `docs/11_*.md`)
| File Path | Focus Area | Production & Research Contents |
|---|---|---|
| [`docs/01_SYSTEM_ARCHITECTURE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/01_SYSTEM_ARCHITECTURE.md) | Enterprise Topology | 3-tier React $\rightarrow$ Node `:3000` $\rightarrow$ FastAPI `:8000` architecture, complete inventory of all **6 web interfaces/HTML portals**, security/redaction rules, and circuit-breaker resilience patterns. |
| [`docs/02_DATASET_AND_FEATURE_ENGINEERING.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md) | Data Contracts & Ablations | Audits all `17` raw features, missingness, `StandardScaler` + `OneHotEncoder` + date decomposition, the frozen `29`-feature baseline contract, `28`-feature Cluster-ablated intake contract, `27`-feature no-amount ablation, and chronological temporal validation split. |
| [`docs/03_APPROACH_1_CLASSICAL_ML.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/03_APPROACH_1_CLASSICAL_ML.md) | Classical ML & Adjudication | Formulations of 5 classical classifiers + `DenseMLP`, asymmetric cost matrix ($C_{FN}=\$10,000, C_{FP}=\$150$, Bayes threshold $\approx 0.01478$), Brier calibration, permutation importance (`average_precision`) + directional baseline-deviation XAI, `DocumentVerifier`, ReportLab dossiers, and SQLite persistence. |
| [`docs/04_APPROACH_2_DEEP_LEARNING.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/04_APPROACH_2_DEEP_LEARNING.md) | PyTorch Tabular Deep Learning | Layer topologies and parameter counts for `MLP` (`4,033`), `ResidualMLP` (`18,625`), `CNN1D` (`15,345`), `TabTransformer` (`84,993`), and unsupervised `Autoencoder` (`2,599`, `0.1286` threshold), class-weighted BCE loss (`BCEWithLogitsLoss`), and research root-cause analysis of reconstruction anomaly failure. |
| [`docs/05_APPROACH_3_AGENTIC_AI.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/05_APPROACH_3_AGENTIC_AI.md) | Agentic Chain-of-Custody | Details the deterministic `v0.2.0` 6-agent pipeline (`ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer` $\rightarrow$ `decision-policy` $\rightarrow$ `audit`), Pydantic schemas, exact additive rule attribution, and gateway/frontend integration. |
| [`docs/06_BACKEND_GATEWAY_NODE_API.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/06_BACKEND_GATEWAY_NODE_API.md) | Express Gateway (`:3000`) | Documents `env.ts`, `server.ts`, CORS allowlist, `requireAuth` (`auth.ts`), ML/DL reverse-proxy error propagation, static benchmark JSON endpoints, `chat.ts` (`openrouter/free` / `gemini-3.5-flash-lite`), and `POST /agentic/predict`. |
| [`docs/07_FRONTEND_WEB_DASHBOARD.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/07_FRONTEND_WEB_DASHBOARD.md) | React Dashboard (`:5173`) | Component tree (`App.tsx`, 4 pages, agentic suite vs 6 UI cards / 4 API execution stages), `AbortController` `api.ts` client, `useApiHealth` / `useTheme` / `useScrollReveal` hooks, and dark/light CSS token system. |
| [`docs/08_ML_INFERENCE_MICROSERVICE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/08_ML_INFERENCE_MICROSERVICE.md) | FastAPI Service (`:8000`) | Documents `GET /health` (`{"status": "ok"}`), `POST /predict/{ml,dl}` and `/predict`, strict `ClaimInput` (`extra="forbid"`), LRU caching (`classical_service.py`), `torch.inference_mode()` (`dl_service.py`), Autoencoder sigmoid mapping, and `smoke_test.py`. |
| [`docs/09_SUBMISSION_STANDALONE_LABORATORY.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/09_SUBMISSION_STANDALONE_LABORATORY.md) | Standalone Submission Lab (`:8080`) | Pure JS `engine.mjs` parameter-level inference, `<= 1e-5` JS-vs-Python numerical parity verification (`check_browser.mjs`), 4-regime pipeline runner, automated Word/PowerPoint builders, and `START_DEMO.ps1`. |
| [`docs/10_FILE_BY_FILE_CATALOG.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/10_FILE_BY_FILE_CATALOG.md) | Complete Master Catalog | High-density file-by-file encyclopedia indexing every source, script, model, dataset, evaluation plot, HTML portal, deliverable, root artifact, and `docs/` guide in the workspace. |
| [`docs/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md) | Operations & Runbook | Production launch sequences for all ports (`5173`, `3000`, `8000`, `8001`, `8020`, `8080`), liveness checks, PowerShell verification scripts, concurrency benchmarks (`concurrency_stress_test_results.json`), troubleshooting, and container reference. |

### Deep File-by-File Module Encyclopedias (`docs/FILES_*.md`)
| File Path | Module Covered | Technical Scope |
|---|---|---|
| [`docs/FILES_ROOT_AND_DOCS.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_ROOT_AND_DOCS.md) | Root `/` & `docs/` | Complete specification of all `8` root artifacts (`README.md`, `DECISIONS.md`, `PROJECT_PROGRESS.md`, `.env`, `.gitignore`, `.xlsx`, `.pdf`, `.docx`) and all `21` documentation files inside `docs/`. |
| [`docs/FILES_FRONTEND.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_FRONTEND.md) | `frontend/` | Symbol-level specification of Vite/TS configs, `App.tsx`, `types.ts`, all 4 pages, all 7 agentic components/data files, 3 shared UI components, 4 `lib/` hooks/clients, and 6 stylesheets. |
| [`docs/FILES_BACKEND.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_BACKEND.md) | `backend/node-api/` | Detailed specification of Express server setup, health/ML/chat/agentic routers, mirrored `shared/schemas.ts`, npm lockfile, and `src/**/.gitkeep` architecture placeholders. |
| [`docs/FILES_ML_SERVICE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_ML_SERVICE.md) | `ml-service/` | Line-by-line overview of FastAPI routers, `__init__.py` modules, Pydantic schemas, `classical_service.py`, `dl_service.py`, `mlp_service.py`, and `smoke_test.py`. |
| [`docs/FILES_APPROACH_1.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_1.md) | `Approch-1/` | Exhaustive specification covering all `src/` modules (including `auth_and_chat.py`, `indian_agentic_seeder.py`), `src/models/`, `scripts/`, `webapp/` (`27` routes + `index.html`), `database/` (`claims_decision.db` + `150` bill PDFs), `notebooks/`, `evaluation/`, `logs/`, `paper/`, `docs/`, and `documentation/`. |
| [`docs/FILES_APPROACH_2.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_2.md) | `Approch-2-DL/` | Detailed spec of `requirements.txt`, all `8` PyTorch scripts, all `5` model `.pt` checkpoints, all JSON/NPY results artifacts, training logs, and 4 PNG evaluation curves. |
| [`docs/FILES_APPROACH_3.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_APPROACH_3.md) | `Approach-3-Agentic-AI/` | Complete spec of `run_agentic.py`, `requirements.txt`, `app/main.py`, `app/api/predict.py`, `app/services/xai_service.py`, `app/__init__.py` package markers, and `docs/README.md`. |
| [`docs/FILES_SUBMISSION.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/catalogs/FILES_SUBMISSION.md) | `submission/` | Exhaustive spec covering all `11` build/export/verify scripts, `START_DEMO.ps1`, `.gitignore`, `requirements*.txt`, standalone website assets + `website/dist/models/*.json`, 28 data split artifacts, 40 model files, 26 results JSONs/CSVs, 25 PNG figures, and final Word/PPTX/PDF/ZIP deliverables. |

**Evidence:** `README.md`, `PROJECT_PROGRESS.md`, `docs/README.md`, `docs/index.html`, `docs/10_FILE_BY_FILE_CATALOG.md`, `docs/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`.
