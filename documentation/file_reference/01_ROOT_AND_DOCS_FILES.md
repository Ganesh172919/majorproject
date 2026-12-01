# 01 · Root Directory & Documentation Portal Reference

> **Scope:** Exhaustive technical specification of all root-level project files, environment contracts, canonical clinical claims workbook, project statement PDF, standalone HTML documentation viewer [`docs/index.html`](../../docs/index.html), and the consolidated documentation structure inside `documentation/`.
>
> **File Count Summary:** **5 non-`.md` files** (`.env`, `.gitignore`, `Health Insurance Fraud Claims.xlsx`, `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf`, `docs/index.html`) + **all `.md` files relocated to `documentation/`** (including `readmes/README.md` and `readmes/docs/README.md`). Exactly **zero `.md` files** exist outside the single `documentation/` folder.

---

## 1. Root Configuration & Environment Files

### `.env` (`3,832` bytes · Git-Ignored)

- **Role:** Primary runtime environment configuration file holding local LLM provider API keys, key-rotation pools, endpoint URLs, model routing slugs, and SQLite/FastAPI server bindings for the Approach 1 unified portal and multi-approach `/api/chat` backend.
- **Git / Security Status:** Explicitly excluded via `.gitignore` line 15 (`.env`). **Zero literal secret values are stored or replicated in any documentation or log output.**
- **Declared Environment Keys (`25` keys total):**

| Category | Variable Name | Purpose & Consumption Contract |
|---|---|---|
| OpenRouter LLM | `OPENROUTER_API_KEY` | Primary OpenRouter bearer key consumed by [`Approch-1/src/decision_model.py`](../../Approch-1/src/decision_model.py) |
| OpenRouter LLM | `OPENROUTER_FALLBACK_KEY` | Secondary OpenRouter key inspected when the primary key hits HTTP 429 or auth failure |
| OpenRouter LLM | `OPENROUTER_KEY_POOL` | Comma-separated key rotation pool for bounded retries |
| OpenRouter LLM | `OPENROUTER_MODEL` | Primary chat completion model slug (governed by `is_free_openrouter_model()` unless paid slugs are explicitly unlocked) |
| OpenRouter LLM | `OPENROUTER_FALLBACK_MODEL` | Backup free-tier model slug for OpenRouter fallback attempts |
| OpenRouter LLM | `OPENROUTER_BASE_URL` | OpenAI-compatible base endpoint (`https://openrouter.ai/api/v1`) |
| Groq LLM | `GROQ_API_KEY` | Primary Groq API credential for Stage 2 provider fallback |
| Groq LLM | `GROQ_KEY_POOL` | Comma-separated Groq rotation keys |
| Groq LLM | `GROQ_MODEL` | Primary Groq chat model identifier |
| Groq LLM | `GROQ_FALLBACK_MODEL` | Secondary Groq model identifier |
| Groq LLM | `GROQ_BASE_URL` | Groq OpenAI-compatible base URL |
| Gemini LLM | `GEMINI_API_KEY` | Google Gemini API credential (`ClaimDecisionModel._call_gemini_adjudication` via OpenAI-compat endpoint and Node gateway fallback chat) |
| Gemini LLM | `GEMINI_KEY_POOL` | Comma-separated Gemini API key pool |
| Gemini LLM | `GEMINI_OAUTH_TOKEN` | Optional OAuth token slot present in root & `backend/node-api/.env` |
| Gemini LLM | `GEMINI_MODEL` | Gemini model slug (`gemini-2.0-flash` / runtime override) |
| Fireworks LLM | `FIREWORKS_API_KEY` | Primary Fireworks AI API key for Stage 4 cloud fallback |
| Fireworks LLM | `FIREWORKS_KEY_POOL` | Comma-separated Fireworks rotation key pool |
| Fireworks LLM | `FIREWORKS_MODEL` | Fireworks model identifier |
| Fireworks LLM | `FIREWORKS_BASE_URL` | Fireworks inference base URL |
| Optional Providers | `XAI_API_KEY` | Reserved key slot present in `.env` (`3,832` B) |
| Optional Providers | `TOGETHER_API_KEY` | Reserved key slot present in `.env` (`3,832` B) |
| Webapp & DB | `DATABASE_PATH` | Relative SQLite database path (`database/claims_decision.db`) read by [`Approch-1/src/config.py`](../../Approch-1/src/config.py) and overridden in tests |
| Webapp & DB | `WEBAPP_HOST` | Bind host for Uvicorn (`127.0.0.1` loopback default) |
| Webapp & DB | `WEBAPP_PORT` | Bind port for the unified clinical portal (`8001`) |
| Webapp & DB | `WEBAPP_DEBUG` | Boolean debug flag for local development |

- **Loading Precedence:**
  - In Python (`Approch-1/src/config.py`), `Approch-1/.env` and root `.env` share the same 25-key layout (`3,832` B each); `python-dotenv` / manual loader populates unset environment variables without clobbering process-level test overrides.
  - In Node (`backend/node-api/src/env.ts`), `loadEnv` checks `backend/node-api/.env` (`3,832` B) and parent root `.env`, recording loaded paths into `loadedEnvFiles`.

---

### `.gitignore` (`611` bytes · `54` lines)

- **Role:** Repository-wide exclusion specification preventing virtual environments, bytecode caches, secret `.env` files, logs, build artifacts, and temporary files from entering version control.
- **Rule Breakdown:**
  - **Python environments (`L1–L5`):** `.venv/`, `venv/`, `env/`.
  - **Python caches & test state (`L6–L10`, `L27–L30`):** `__pycache__/`, `*.py[cod]`, `*$py.class`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`.
  - **Jupyter (`L11–L12`):** `.ipynb_checkpoints/`.
  - **Secrets (`L14–L17`):** `.env`, `.env.*`, with explicit negation `!.env.example` so redacted templates remain tracked.
  - **IDE & OS (`L19–L25`):** `.vscode/`, `.idea/`, `.DS_Store`, `Thumbs.db`.
  - **Logs, Temp, Packaging (`L32–L42`):** `*.log`, `*.tmp`, `*.temp`, `build/`, `dist/`, `*.egg-info/`.
  - **Node & Frontend (`L44–L49`):** `node_modules/`, `.next/`, `coverage/`.
  - **Submission Build State (`L51–L54`):** `.submission-venv/`, `submission/.build/`, `.chart-data-*/`.

---

## 2. Canonical Raw Dataset & Specification PDF

### `Health Insurance Fraud Claims.xlsx` (`886,099` bytes)

- **Role:** Immutable single-source-of-truth clinical & billing claims workbook powering Approaches 1, 2, 3, and all 4 experimental regimes in `submission/`. An identical binary copy exists at `Approch-1/data/raw/Health Insurance Fraud Claims.xlsx` (`source_copy_identical: true` verified in `submission/results/dataset_audit.json`).
- **Global Dimensions & Integrity:**
  - **Rows:** `4,500` claims (`0` duplicate rows, `0` missing values across all `19` columns).
  - **Date Span:** `2022-07-09` to `2024-07-08` (`731` unique dates).
  - **Class Imbalance:** `4,230` `Legitimate` (`94.0%`) vs `270` `Fraud` (`6.0%` prevalence).
- **Exact Column-by-Column Schema & Empirical Statistics:**

| # | Column Name | Dtype | Unique Values | Distribution / Range & Domain Semantics | Baseline Modeling Status |
|---:|---|---|---:|---|---|
| 1 | `ClaimID` | `str` | 4,500 | 100% unique primary claim identifier | Excluded (ID column; leakage risk) |
| 2 | `PatientID` | `str` | 4,500 | 100% unique patient identifier | Excluded (ID column) |
| 3 | `ProviderID` | `str` | 4,500 | 100% unique provider identifier | Excluded (ID column) |
| 4 | `ClaimAmount` | `float64` | 4,490 | Range `[100.12, 9997.20]`, overall mean `5014.2039`; Fraud `[7465.07, 9978.43]` (mean `8733.57`) vs Legit `[100.12, 9997.20]` (mean `4776.80`) | **Numeric feature** (retained in baseline/intake/temporal; ablated in `no_amount`) |
| 5 | `ClaimDate` | `datetime64` | 731 | `[2022-07-09, 2024-07-08]`; temporal cutoffs `2023-11-21` & `2024-03-10` in chronological split | Engineered into `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek` (`3` numeric cols) |
| 6 | `DiagnosisCode` | `str` | 4,495 | Near-unique ICD-like diagnosis code | Excluded (high-cardinality ID; rule-parsed in Approach 3) |
| 7 | `ProcedureCode` | `str` | 4,495 | Near-unique CPT-like procedure code | Excluded (high-cardinality ID; rule-parsed in Approach 3) |
| 8 | `PatientAge` | `int64` | 100 | Range `0–99`, mean `49.8384` | **Numeric feature** |
| 9 | `PatientGender` | `str` | 2 | `F` (`2,282`), `M` (`2,218`) | One-hot encoded (`2` cols) |
| 10 | `ProviderSpecialty` | `str` | 5 | `Pediatrics` (`955`), `Cardiology` (`907`), `Orthopedics` (`893`), `General Practice` (`880`), `Neurology` (`865`) | One-hot encoded (`5` cols) |
| 11 | `ClaimStatus` | `str` | 3 | `Approved` (`1,522`), `Denied` (`1,512`), `Pending` (`1,466`) | **Strictly excluded** (`LEAKY_COLUMNS`: post-adjudication target leakage) |
| 12 | `PatientIncome` | `float64` | 4,500 | Range `[20006.87, 149957.52]`, mean `84384.2841` | **Numeric feature** |
| 13 | `PatientMaritalStatus` | `str` | 4 | `Married` (`1,181`), `Widowed` (`1,127`), `Divorced` (`1,101`), `Single` (`1,091`) | One-hot encoded (`4` cols) |
| 14 | `PatientEmploymentStatus` | `str` | 4 | `Employed` (`1,188`), `Unemployed` (`1,141`), `Student` (`1,110`), `Retired` (`1,061`) | One-hot encoded (`4` cols) |
| 15 | `ProviderLocation` | `str` | 3,876 | High-cardinality city/clinic string | Excluded (high-cardinality column) |
| 16 | `ClaimType` | `str` | 4 | `Outpatient` (`1,152`), `Routine` (`1,149`), `Inpatient` (`1,128`), `Emergency` (`1,071`) | One-hot encoded (`4` cols) |
| 17 | `ClaimSubmissionMethod` | `str` | 3 | `Paper` (`1,544`), `Phone` (`1,495`), `Online` (`1,461`) | One-hot encoded (`3` cols) |
| 18 | `Cluster` | `int64` | 4 | `0–3` (mean `1.5031`); **Cluster 1 holds `267/270` (`98.9%`) fraud claims** vs `833` legit; Cluster 3 holds `3` fraud vs `1,149` legit; Clusters 0 & 2 hold `0` fraud (`1,144` & `1,104` legit) | Retained as numeric feature in **29-feature baseline**; ablated out in **28-feature intake / temporal** and **27-feature no_amount** |
| 19 | `ClaimLegitimacy` | `str` | 2 | `Legitimate` (`4,230`), `Fraud` (`270`) | Binary target (`Fraud -> 1`, `Legitimate -> 0`) |

---

### `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf` (`6,672` bytes · `2` pages)

- **Role:** Original IIIT Dharwad B.Tech Mini-Project 2 problem statement and academic scope specification PDF.
- **Integration:** Indexed directly in [`Approch-1/src/agentic_engine.py`](../../Approch-1/src/agentic_engine.py) (`DOC_CATALOG_ITEMS["project_statement"]`) and served interactively via `GET /api/docs/view?doc_key=project_statement` using `pymupdf` text extraction.

---

## 3. Master HTML Portal & Consolidated Documentation Hub

### `docs/index.html` (`31,083` bytes · `544` lines)

- **Role:** Static dark-mode browser documentation viewer retained under `docs/index.html` so browser bookmarks and static previews continue functioning without leaving any `.md` files outside `documentation/`.
- **Architecture & Interactive Controls:**
  - **Styling & Typography:** Inline CSS dark palette (`--bg-base: #0B0F19`, `--bg-surface: #111827`, `--primary: #0EA5E9`, `--accent: #6366F1`, risk tokens `--risk-{low,med,high,crit}`), fixed `320px` sidebar, and sticky searchable navigation.
  - **Searchable Sidebar & Navigation:** Embedded JS function `filterNav()` performs real-time case-insensitive filtering over navigation links across all engineering sections and file-specification blocks.
  - **Consolidation Cross-Links:** References `documentation/file_reference/01_ROOT_AND_DOCS_FILES.md` through `08_SUBMISSION_FILES.md`, `documentation/catalogs/FILES_*.md`, and `documentation/readmes/`.

### Consolidated Documentation Layout (`documentation/`)

All `.md` documents across the repository are consolidated in `documentation/`:
1. **Master Hub:** [`documentation/README.md`](../README.md) — The single master table of contents.
2. **Relocated Root & Directory Readmes (`documentation/readmes/`):**
   - [`readmes/README.md`](../readmes/README.md) (relocated root README)
   - [`readmes/docs/README.md`](../readmes/docs/README.md) (relocated `docs/README.md`)
   - Subsystem READMEs under `readmes/Approch-1/`, `readmes/Approch-2-DL/`, `readmes/Approach-3-Agentic-AI/`, `readmes/backend/`, `readmes/frontend/`, `readmes/ml-service/`, `readmes/submission/`.
3. **Moved Engineering Guides (`documentation/guides/` — `11` files):**
   - [`01_SYSTEM_ARCHITECTURE.md`](../guides/01_SYSTEM_ARCHITECTURE.md)
   - [`02_DATASET_AND_FEATURE_ENGINEERING.md`](../guides/02_DATASET_AND_FEATURE_ENGINEERING.md)
   - [`03_APPROACH_1_CLASSICAL_ML.md`](../guides/03_APPROACH_1_CLASSICAL_ML.md)
   - [`04_APPROACH_2_DEEP_LEARNING.md`](../guides/04_APPROACH_2_DEEP_LEARNING.md)
   - [`05_APPROACH_3_AGENTIC_AI.md`](../guides/05_APPROACH_3_AGENTIC_AI.md)
   - [`06_BACKEND_GATEWAY_NODE_API.md`](../guides/06_BACKEND_GATEWAY_NODE_API.md)
   - [`07_FRONTEND_WEB_DASHBOARD.md`](../guides/07_FRONTEND_WEB_DASHBOARD.md)
   - [`08_ML_INFERENCE_MICROSERVICE.md`](../guides/08_ML_INFERENCE_MICROSERVICE.md)
   - [`09_SUBMISSION_STANDALONE_LABORATORY.md`](../guides/09_SUBMISSION_STANDALONE_LABORATORY.md)
   - [`10_FILE_BY_FILE_CATALOG.md`](../guides/10_FILE_BY_FILE_CATALOG.md)
   - [`11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`](../guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md)
4. **Subsystem Catalogs (`documentation/catalogs/` — `8` files):**
   - [`FILES_ROOT_AND_DOCS.md`](../catalogs/FILES_ROOT_AND_DOCS.md), [`FILES_APPROACH_1.md`](../catalogs/FILES_APPROACH_1.md), [`FILES_APPROACH_2.md`](../catalogs/FILES_APPROACH_2.md), [`FILES_APPROACH_3.md`](../catalogs/FILES_APPROACH_3.md), [`FILES_BACKEND.md`](../catalogs/FILES_BACKEND.md), [`FILES_FRONTEND.md`](../catalogs/FILES_FRONTEND.md), [`FILES_ML_SERVICE.md`](../catalogs/FILES_ML_SERVICE.md), [`FILES_SUBMISSION.md`](../catalogs/FILES_SUBMISSION.md).
5. **Relocated Module Deliverables & Notes (`documentation/modules/`):**
   - `modules/root/PROJECT_PROGRESS.md`
   - `modules/Approch-1/KEY_RESULTS.md`, `results.md`, `docs/`, `documentation/`, `evaluation/`, `paper/`
   - `modules/submission/deliverables/PROJECT_LOGBOOK.md`, `VIVA_VOCE_PREPARATION_GUIDE.md`

---

**Navigation:** [Documentation Hub](../README.md) · [00 File Index](00_FILE_INDEX.md) · [02 Approach 1 →](02_APPROACH_1_FILES.md)
