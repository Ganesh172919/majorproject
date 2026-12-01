# Approach 1 Interactive Adjudication Web Service (`Approch-1/webapp/`)

> **Application Type:** Clinical Adjudication Portal & Decision Intelligence Web Application  
> **Framework:** FastAPI + Jinja2 Templates + HTML5/CSS3/JavaScript  
> **Default Port:** `8001` (Configured via `src/config.py` as `WEBAPP_PORT=8001`)  
> **Lead Developer:** J. Ganesh (23BDS024) · IIIT Dharwad · Adviser: Prof. Ramesh Athe

---

## 1. Architectural Overview and Portal Capabilities

The `Approch-1/webapp/` portal is a specialized, self-contained clinical claims evaluation service built directly on FastAPI. It unifies classical machine learning inference, explainable AI (XAI) waterfall charts, relational SQLite auditing, and multi-provider LLM clinical reasoning into a single interactive interface.

```mermaid
flowchart TD
    User["Claims Adjuster / Medical Auditor"]

    subgraph Webapp Server [FastAPI @ Port 8001]
        App["app.py (FastAPI + Jinja2)"]
        Templates["templates/index.html"]
        Static["Evaluation Figures & PDFs"]
    end

    subgraph Machine Learning & XAI
        Preprocessor["transform_single_claim() / transform_batch_claims()"]
        Models["6 Models: LR, RF, XGB, SVM, GB, DenseMLP"]
        CrossParadigm["Cross-Paradigm Bridge: Approach 2 DL + Approach 3 Agentic"]
        XAI["explain_single_claim() (Directional Baseline Attribution)"]
    end

    subgraph Forensic & Clinical Reasoning
        LLMEngine["ClaimDecisionModel<br/>(OpenRouter -> Groq -> Google Gemini -> Fireworks -> Heuristics)"]
        DocVerify["DocumentVerifier (pypdf Invoice Parser & Tamper Audit)"]
        Dossier["DossierGenerator (ReportLab Forensic Audit PDF)"]
        DB["SQLite Database (claims_decision.db)"]
    end

    User -->|Accesses Portal GUI| App
    App --> Templates
    App --> Preprocessor --> Models --> XAI
    App --> CrossParadigm
    App --> LLMEngine
    App --> DocVerify
    App --> Dossier
    App --> DB
```

---

## 2. Comprehensive Feature Matrix

1. **Simultaneous Multi-Model Inference:**
   - Evaluates a submitted claim across all 6 models in parallel:
     - `Random Forest` (Breiman bagging, 300 trees)
     - `XGBoost` (Gradient tree boosting, `scale_pos_weight=15.67`)
     - `Histogram-Based Gradient Boosting` (Discrete integer binning)
     - `Support Vector Machine` (RBF kernel, Platt probability calibration)
     - `Logistic Regression` (L2 balanced regularization)
     - `DenseMLP` (Tabular Deep Learning Multi-Layer Perceptron: 128-64-32 ReLU)
2. **Local Explainable AI (XAI) Waterfall Feature Attribution:**
   - Evaluates normalized baseline-deviation feature contributions via `explain_single_claim()`.
   - Identifies the top 5 positive (risk-increasing) and top 5 negative (risk-mitigating) features.
   - Renders interactive Chart.js horizontal waterfall attribution bars.
3. **Cross-Paradigm Consensus Synthesis:**
   - Also invokes the Approach 2 PyTorch Deep Learning suite (`evaluate_deep_learning_suite()` calling `ml-service/app/services/dl_service.py`) and an in-process 4-stage Approach 3 Agentic evaluator (`evaluate_agentic_pipeline()`), computing inter-paradigm agreement.
4. **Multi-Provider Resilient LLM Decision Engine:**
   - Integrates `ClaimDecisionModel` with multi-key rotation across OpenRouter, Groq, and Fireworks AI.
   - Automatically falls back to the embedded Clinical Heuristic Decision Engine upon network timeout or rate limit (HTTP 429), guaranteeing 100% operational uptime.
5. **Relational SQLite Auditing:**
   - Automatically writes every evaluated claim, model scores, XAI breakdown, and clinical reasoning verdict into `database/claims_decision.db`.
6. **Clinical Document Verification & Invoice PDF Parser:**
   - Allows users to upload hospital billing statements (`.pdf`), parses text via `pypdf`, auto-populates claim fields, and audits `150` benchmark invoices (`100` core synthetic + `50` Indian Agentic cases) for tampering.
7. **High-Throughput Batch Triage Service:**
   - Accepts portfolio JSON or `.csv`/`.xlsx` spreadsheets and scores N claims simultaneously via vectorized preprocessing.
8. **Forensic Audit Dossier & IEEE Publication Downloads:**
   - Compiles official Claim Adjudication Certificates via ReportLab (`dossier_generator.py`) and serves compiled IEEE Paper / Technical Report PDFs and LaTeX source.
9. **Session Authentication & Conversational "Talk with All Models" Panel (`src/auth_and_chat.py`):**
   - `PBKDF2-HMAC-SHA256` user registration/sign-in with `hf_session` cookies, per-user evaluation & chat history retrieval (`user_chat_logs`), and an interactive chat panel querying live loaded models across Approaches 1–4.

---

## 3. File-by-File Technical Directory Reference

- [`app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py):
  - Main FastAPI application script (`1,290` lines of Python, `54,802` bytes), mounting [`auth_and_chat_router`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py).
  - Preloads preprocessor, training XAI baseline vector, 6 sklearn/joblib models, SQLite personas, and `ClaimDecisionModel` on startup.
  - **Complete Verified Endpoint Inventory (41 Routes: 33 in `app.py` + 8 in `src/auth_and_chat.py`):**
  > [!NOTE] Added in `app.py` & `auth_and_chat.py`
  > Recent additions include `/api/diagnostics/requests`, `/api/validation/latest`, `/api/validation/evidence`, `/api/experiments/matrix`, `/api/deliverables/{artifact}`, `/api/users`, `/api/claims/recent`, `/api/claims/{claim_id}`, `/api/deep-learning/summary`, `/api/figures/dl/{fig_name}`, `/api/dataset/summary`, `/api/benchmark/all`, `/api/benchmark/indian`, and `POST /api/chat`. See [`templates/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/templates/index.html) (`3,490` lines, `253,825` bytes) and [`static/research.js`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/research.js) (`114` lines, offline bundled assets in `static/`).
  > *(Verified 2026-11-11 on disk: `app.py` is `1,570` lines / `71,308` B with **`36`** route decorators + **`8`** in `src/auth_and_chat.py` = **`44` HTTP endpoints** total; `templates/index.html` is `3,737` lines / `277,204` B.)*
    - `GET /`: Renders the interactive adjudication portal (`templates/index.html`).
    - `GET /api/health`: Validates loaded models, preprocessor readiness, feature count, and SQLite status.
    - `GET /api/users`: Lists seeded auditor personas from SQLite.
    - `GET /api/claims/samples`: Returns 4 curated sample clinical claims for one-click testing.
    - `GET /api/claims/recent`: Retrieves up to 50 recent adjudicated claims from SQLite.
    - `GET /api/claims/{claim_id}`: Returns full SQLite record, 6-model telemetry, and audit trail for a claim.
    - `POST /api/evaluate`: Synchronously evaluates a single claim (29-feature preprocessing, 6-model classical/MLP inference, Approach 2 DL suite, 4-stage agentic synthesis, `explain_single_claim()` XAI, LLM/heuristic adjudication, SQLite persistence).
    - `GET /api/batch/sample-portfolio`: Returns a balanced 20-claim portfolio (10 legitimate, 10 fraud) from the benchmark database.
    - `POST /api/batch/evaluate`: Runs vectorized batch inference across arbitrary claim arrays with throughput metrics.
    - `POST /api/batch/upload-evaluate`: Parses uploaded `.csv` or `.xlsx` files into batch evaluation.
    - `GET /api/benchmark/all`: Returns all `150` seeded benchmark claims (`100` core synthetic + `50` Indian Agentic via `get_all_benchmark_claims(include_indian=True)`) with ground-truth labels and audit statuses.
    - `GET /api/benchmark/indian`: Returns all `50` Indian real-data Agentic AI cases and aggregate `evaluation/indian_agentic_benchmark.json` summary.
    - `GET /api/benchmark/bills/{claim_id}`: Downloads the paired hospital billing statement PDF for a benchmark claim.
    - `GET /api/benchmark/bills/{claim_id}/verify`: Cross-validates tabular claim values against the attached statement PDF via `DocumentVerifier`.
    - `POST /api/bills/parse-upload`: Extracts clinical fields from an uploaded hospital billing PDF via `pypdf`.
    - `GET /api/claims/{claim_id}/dossier`: Compiles and downloads the official Claim Adjudication Certificate & SIU Dossier PDF via ReportLab.
    - `POST /api/auth/register` & `POST /api/auth/login` & `POST /api/auth/logout` & `GET /api/auth/me`: User registration, login, session invalidation, and active profile endpoints (`hf_session` cookie).
    - `GET /api/claims/my-history`: Retrieves authenticated user's saved claim evaluations (`50` max) and persisted multi-approach chat answers (`30` max).
    - `POST /api/chat`: Conversational "Talk with All Models" endpoint querying live Approaches 1, 2, 3, and 4 with inline parameter parsing and SQLite logging (`user_chat_logs`).
    - `GET /api/benchmarks`: Serves `evaluation/benchmark_comparison.json`.
    - `GET /api/paper/pdf`: Serves (or builds on demand) `paper/IEEE_RESEARCH_PAPER.pdf`.
    - `GET /api/report/pdf`: Serves (or builds on demand) `documentation/APPROACH_1_TECHNICAL_REPORT.pdf`.
    - `GET /api/paper/tex`: Downloads `paper/ieee_paper.tex` LaTeX source.
    - `GET /api/figures/{fig_name}`: Serves high-DPI figures from `paper/figures/`.
- [`templates/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/templates/index.html):
  - Rich single-file HTML/Tailwind/Chart.js Jinja2 template (`253,825` bytes, `3,490` lines).
  - Includes guest/authenticated header bar (`openLoginBtn`, `openRegisterBtn`, `openMyHistoryBtn`), interactive claim form, 6-model + 4-paradigm comparison panels, Chart.js XAI waterfall charts, PDF invoice parser/dropzone, **Talk with All Models** multi-approach chat panel, `loadIndianAgenticSummaryCard()` (`50 Indian Agentic Summary`), `benchmarkModal`, `billsModal` (`150 Bills (50 Indian Agentic)`), and `batchModal`.
- [`static/`](static/README.md): Local offline vendor assets (`app.css` compiled Tailwind CSS, Chart.js `4.4.8`, FontAwesome `6.4.0` CSS + webfonts) plus [`research.js`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/research.js) (`114` lines, `8,103` bytes), eliminating runtime external CDN dependencies.

---

## 4. How to Run the Approach 1 Portal

From the project root:

```powershell
# Navigate to project root
cd c:\Users\RAVIPRAKASH\mini-project

# Launch the dedicated Approach 1 web server
python Approch-1\scripts\run_webapp.py
```
Or directly via Uvicorn:
```powershell
python -m uvicorn webapp.app:app --host 127.0.0.1 --port 8001 --app-dir Approch-1
```

- **Portal URL:** `http://127.0.0.1:8001`
- **Interactive Swagger Docs:** `http://127.0.0.1:8001/docs`
