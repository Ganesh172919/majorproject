# System Architecture & Engineering Blueprint

## 1. Architectural Philosophy and Design Principles

The Health Insurance Fraud Intelligence Platform is engineered to bridge the gap between academic machine learning research and enterprise production deployment. Healthcare claims adjudication is subject to strict regulatory, compliance, latency, and explainability requirements (CMS guidelines, HIPAA audit standards, and GDPR Article 22 regarding automated decision-making).

The system design adheres to five core engineering principles:

```mermaid
graph LR
    A[Decoupled Microservices] --> B[Contract-Driven Interfaces]
    B --> C[Resilient Failover]
    C --> D[Strict Data Isolation]
    D --> E[Zero-Dependency Portability]
```

1. **Decoupled Microservices:** Separate presentation (React), API orchestration/gateway security (Node.js/Express), and compute-heavy matrix inference (Python/FastAPI) to allow independent horizontal scaling and distinct runtime environments.
2. **Contract-Driven Interfaces:** All inter-process communication relies on frozen, versioned schemas (Pydantic models in Python, TypeScript interfaces in Node/React). Input mutations or schema drift trigger early validation errors before matrix computation occurs.
3. **Resilient Failover & Fault Tolerance:** If an upstream machine learning service or external LLM API encounters an outage, timeout, or rate limit, execution fails over through a structured cascade down to deterministic clinical heuristic rules, ensuring zero downtime for adjudication workflows.
4. **Strict Component Isolation:** Classical ML (Approach 1), Deep Learning (Approach 2), and Agentic AI (Approach 3) maintain isolated directories and independent environments, avoiding cross-contamination of dependencies or accidental overwriting of historical artifacts.
5. **Zero-Dependency Research Portability:** In addition to the multi-tier production stack, the platform includes a self-contained, client-side browser inference laboratory (`submission/website/`) capable of executing linear, decision tree, SVM, and deep neural network inference directly in any standard browser without requiring Python, CUDA, or server runtimes.

---

## 2. Multi-Tier Production Topology

The production architecture operates across three distinct process boundaries connected via internal loopback HTTP networking:

```mermaid
sequenceDiagram
    autonumber
    actor User as Claims Adjuster / Auditor
    participant React as React Frontend (:5173)
    participant Node as Node.js Gateway (:3000)
    participant FastAPI as Python ML Service (:8000)
    participant Agentic as Agentic Endpoint (Node :3000 / Py :8020)
    participant Storage as SQLite & Checkpoints

    User->>React: Enters claim details or loads synthetic sample
    React->>Node: POST /api/dl/predict?model=TabTransformer
    Note over Node: Gateway validates request payload,<br/>enforces CORS, injects trace ID
    Node->>FastAPI: POST /predict/dl?model=TabTransformer
    Note over FastAPI: Validates Pydantic schema,<br/>extracts temporal dates,<br/>transforms features via cached preprocessor,<br/>evaluates PyTorch model
    FastAPI->>Node: 200 OK {prediction, fraud_score, metadata}
    Node->>React: 200 OK {prediction, fraud_score, metadata}
    React->>User: Renders score gauge, classification banner, risk flags

    opt Agentic Chain-of-Custody Request
        User->>React: Triggers Multi-Agent Risk Analysis
        React->>Node: POST /agentic/predict
        Node->>Agentic: Proxy to Python Agentic Service
        Agentic->>Storage: Verify claims & retrieve clinical history
        Agentic->>Node: Returns 6-agent audit trail & exact additive attribution
        Node->>React: Delivers immutable chain-of-custody log
        React->>User: Displays step-by-step agent cards & timeline
    end
```

### Detailed Network & Port Allocations

| Service Name | Technology Stack | Working Directory | Default Port | Primary Responsibilities |
|---|---|---|---|---|
| **Frontend UI** | React 18, Vite, TypeScript, Custom CSS | `frontend/` | `5173` | Interactive visual dashboard, model switching, risk visualization, live claims entry, chat copilot. |
| **Node.js Gateway** | Node.js 18+, Express, TypeScript (`tsx`) | `backend/node-api/` | `3000` | API orchestration, reverse proxy, endpoint aggregation, request routing, serving pre-computed benchmark results. |
| **Python ML Microservice** | FastAPI, Uvicorn, PyTorch, scikit-learn, joblib | `ml-service/` | `8000` | High-throughput model inference, memory-cached preprocessors, PyTorch neural forward passes, scikit-learn tree traversals. |
| **Agentic AI Microservice** | FastAPI, Uvicorn, Pydantic | `Approach-3-Agentic-AI/` | `8020` | Standalone Python multi-agent risk analysis, audit logging with SHA-256 hashes, and explainability extraction (also mirrored in-process on Node `:3000/agentic/predict`). |
| **Standalone Submission Server** | FastAPI, Uvicorn, StaticFiles | `submission/` | `8080` (`serve.py`) / `8001` (`START_DEMO.ps1`) | Serves the zero-dependency in-browser JS inference lab (`website/dist/`) at `/` via `serve.py` (`:8080`) with `package_manifest.json` (`210` files); `START_DEMO.ps1` defaults to `:8001` Clinical Portal. |
| **Clinical Adjudication Portal** | FastAPI, Uvicorn, Jinja2, SQLite, ReportLab, PyPDF, LLM Cascade | `Approch-1/webapp/` | `8001` | Standalone clinical claims portal, 6-model + cross-paradigm consensus scoring, billing OCR verifier, forensic PDF dossiers, batch triage, and LLM reasoning cascade. |

---

## 3. Web Application & HTML Portal Ecosystems (All 6 Web Interfaces)

The repository contains **six distinct websites / interactive HTML interfaces** (three live full-stack/standalone interactive applications and three interactive HTML documentation & architecture portals):

### Ecosystem A (Website 1): Unified Full-Stack Production Dashboard (`frontend/`)
- **Location:** [`frontend/`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/README.md) (`:5173` -> proxies `/api` & `/agentic` to Node `:3000` -> FastAPI `:8000`)
- **Purpose:** The modern React 18 + Vite + TypeScript enterprise web application integrating all three research approaches into a single cohesive UI.
- **Key Modules:**
  - `HomePage.tsx`: Platform executive overview (`108` lines), high-level KPIs, 4 approach cards (`Classical ML`, `Deep Learning`, `Agentic AI`, `Decision model` on `:8001`), and `/api/results/cross-paradigm` cohort comparison table (`heldout_675` vs `balanced_100`).
  - `ClassicalMLPage.tsx`: Live testing interface for all 6 classical/tabular classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`), featuring quick-fill sample presets, calibration badge (`score_is_calibrated`), `SignInRequired` auth gate, live predictions, and full test benchmark tables.
  - `DLPage.tsx`: Deep Learning laboratory supporting all 5 neural architectures (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`), complete with dynamic `/api/results/dl/all` spec strips, `SignInRequired` auth gate, and dedicated anomaly detection interpretation guides.
  - `AgenticPage.tsx`: Multi-agent forensic claim audit console displaying the 6 specialist agent cards (`agent-001`..`agent-006`) while dispatching `POST /agentic/predict` (4 execution events: `ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer`), SVG risk gauge, timeline audit trail, and interactive copilot chat. *(Updated `v0.2.0`: `AgenticPage.tsx` (`267` lines) now maps `POST /agentic/predict` across all **6** ordered stages `ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer` $\rightarrow$ `decision-policy` $\rightarrow$ `audit`, alongside header [`AuthPanel.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/AuthPanel.tsx), [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/auth.ts) `HttpOnly` cookie session state, and [`ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) `401` sign-out synchronization.)*

### Ecosystem B (Website 2): Standalone Research & Demonstration Website (`submission/website/`)
- **Location:** [`submission/website/`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/website/README.md) (`:8080` via `python submission/scripts/serve.py` or static file open; includes `.openai/hosting.json`; note `submission/START_DEMO.ps1` launches the `:8001` Clinical Portal by default)
- **Purpose:** Standalone submission deliverable submitted for evaluation. Runs **without requiring Python, Node.js, PyTorch, or Docker** (`dist/index.html`, `dist/app.mjs`, `dist/engine.mjs`, `dist/style.css`, `dist/examples.json`, `dist/results.json`).
- **Architecture:** Pure client-side JavaScript ES modules (`engine.mjs` and `app.mjs`) executing direct parameter-level mathematical inference inside the browser:
  - Vector matrix multiplication and bias addition for Logistic Regression and PyTorch `MLP`s.
  - Decision tree traversal over pre-exported JSON tree nodes (`submission/website/dist/models/`) with `Math.fround` IEEE 754 float32 precision matching scikit-learn.
  - RBF kernel evaluation and dual coefficient summation for Support Vector Machines.
  - 1D Convolution operations, ReLU activations, and skip connections for `ResidualMLP` and `CNN1D` architectures.

### Ecosystem C (Website 3): Clinical Adjudication Webapp (`Approch-1/webapp/`)
- **Location:** [`Approch-1/webapp/`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/README.md) (`:8001` via FastAPI + Jinja2 `templates/index.html`)
- **Purpose:** Standalone FastAPI + Jinja2 + offline Tailwind/Chart.js clinical adjudication portal (`1,290` lines in `app.py` mounting `src/auth_and_chat.py`, `571` lines) exposing `41` routes (`33` + `8`), launched by `run_webapp.py` or `submission/START_DEMO.ps1`. *(Verified on disk 2026-11-11: `app.py` now spans `1,570` lines with `36` decorators + `8` in `src/auth_and_chat.py` = `44` HTTP routes; `templates/index.html` spans `3,737` lines.)*
- **Capabilities:**
  - Integrated SQLite database connection (`claims_decision.db`, `1,093,632` bytes baseline snapshot; `3,575,808` bytes active on disk as of `2026-11-11`) with PBKDF2-HMAC-SHA256 user accounts, `hf_session` cookies (shared across `:8001` and Node `:3000`, gating `/api/ml/predict`, `/api/dl/predict`, and `/agentic/predict` via `requireAuth`), and `user_chat_logs` history.
  - Automated PDF billing invoice generator (`billing_pdf_generator.py`) and `150` benchmark bill PDFs (`100` `BILL_BENCH-*.pdf` core synthetic in `database/benchmark_bills/` + `50` `BILL_IND-AG-*.pdf` Indian Agentic cases in `database/benchmark_bills/extra_cohort/`).
  - Optical & structural document verifier (`document_verifier.py`) detecting bill tampering and code mismatches.
  - Conversational **"Talk with All Models"** panel (`POST /api/chat`) querying live Approaches 1–4.
  - Multi-provider LLM adjudication engine (`decision_model.py`) cascading across OpenRouter, Groq, Google Gemini (`gemini-3.5-flash-lite`), Fireworks, and deterministic clinical heuristics.
  - Forensic dossier compiler (`dossier_generator.py`) assembling audit PDFs for Special Investigation Units (SIUs).

### Ecosystem D (Websites 4–6): Interactive HTML Documentation & Architecture Portals
1. **Website 4 — Master Interactive Documentation Portal ([`docs/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/docs/index.html)):** Client-side searchable compendium uniting architecture diagrams, the 4 experimental regimes, benchmark tables, all per-file specifications, and quick-start runbooks in a standalone HTML page.
2. **Website 5 — Historical Approach 1 HTML Report ([`Approch-1/docs/full_documentation.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/docs/full_documentation.html)):** Preserved 267-line static HTML documentation bundle with a top historical-snapshot notice banner.
3. **Website 6 — Archify Interactive Architecture Studio ([`Approch-1/docs/archify/interactive.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/docs/archify/interactive.html)):** Preserved 460-line early October 2026 interactive HTML/SVG architecture diagram explorer.

---

## 4. Inter-Service Communication & Data Flow

```mermaid
flowchart TD
    subgraph Browser Client
        UI["React Web Browser"]
    end

    subgraph Node Gateway [Port 3000]
        Router["Express Router"]
        CorsMW["CORS Middleware"]
        ProxyML["Fetch Upstream Client (/api/ml/predict)"]
        ProxyDL["Fetch Upstream Client (/api/dl/predict)"]
        ResultsHandler["Static Benchmark JSON Aggregator"]
    end

    subgraph ML Service [Port 8000]
        FastAPIApp["FastAPI Router"]
        PydanticCheck["Pydantic Validation (ClaimInput)"]
        LRUCache["In-Memory Model & Preprocessor Cache"]
        ClassicalEngine["Classical Engine (scikit-learn / XGBoost)"]
        DLEngine["PyTorch Engine (torch.inference_mode)"]
    end

    UI -->|HTTP POST JSON| CorsMW --> Router
    Router -->|Route: /api/ml/predict| ProxyML
    Router -->|Route: /api/dl/predict| ProxyDL
    Router -->|Route: /api/results/*| ResultsHandler

    ProxyML -->|HTTP POST :8000/predict/ml| FastAPIApp
    ProxyDL -->|HTTP POST :8000/predict/dl| FastAPIApp

    FastAPIApp --> PydanticCheck --> LRUCache
    LRUCache --> ClassicalEngine
    LRUCache --> DLEngine
```

### Protocol Specifications
1. **Serialization:** All wire communication across the gateway and microservices is serialized strictly in UTF-8 JSON.
2. **Timeout Budgets:**
   - Client to Gateway: 20,000 ms (`AbortController` managed in `frontend/src/lib/api.ts`).
   - Gateway to ML Service: Default synchronous `fetch` with 502 Bad Gateway mapping upon connection failure.
3. **Concurrency & Thread Safety:**
   - In `ml-service`, model weights and preprocessors are cached read-only in memory via `@lru_cache` after first load. PyTorch inference runs inside `with torch.inference_mode():` in `.eval()` mode, avoiding autograd graph allocation across concurrent FastAPI/Uvicorn requests.
   - Scikit-learn tree estimators operate under lockless read-only predictions.

---

## 5. Security Architecture, Environment Variables & Credentials

The platform enforces strict security and credential management policies:
1. **API Key Isolation:** External LLM API credentials (OpenRouter, Groq, Google Gemini, Fireworks) are stored exclusively in `.env` files (`Approch-1/.env` / gateway environment) and never committed to version control or bundled into client-facing frontend code.
2. **Key Rotation & Masking:** `Approch-1/src/decision_model.py` implements secure string masking (`_mask_key`), printing only the first 6 and trailing 4 characters to log files to prevent credential leakage in audit trails.
3. **Input Sanitization:**
   - Pydantic models enforce strict boundaries: `ClaimAmount >= 0`, `PatientAge in [0, 120]`, `Cluster in [0, 3]`.
   - String fields with discrete semantics (`PatientGender`, `ProviderSpecialty`, `ClaimType`, etc.) are restricted to strict string literal enumerations, completely preventing SQL or prompt injection through data ingestion layers.
4. **CORS Hardening:** Node.js Express Gateway enables explicit cross-origin resource sharing, permitting requests from `http://localhost:5173` while disallowing unauthorized external web origins in production.
5. **Cookie-Backed Session Sharing & Route Gating:** Port `8001` sets `HttpOnly` `hf_session` cookies (via PBKDF2-HMAC-SHA256 authentication in `Approch-1/src/auth_and_chat.py`), which `backend/node-api/src/routes/auth.ts` proxies (`forwardSetCookies` with `os.tmpdir()` `scrypt` / `node_hf_session` fallback) and enforces via `requireAuth` on `POST /api/ml/predict`, `POST /api/dl/predict`, and `POST /agentic/predict`; the React dashboard syncs auth state via `useSyncExternalStore` (`src/lib/auth.ts`) and triggers `markSignedOut()` on `401` responses in `ExecutionLog.tsx`.

---

## 6. Resilience Design & Graceful Degradation

To ensure uninterrupted operational service in clinical and hospital billing departments, the architecture includes multi-layer graceful degradation:

```mermaid
flowchart TD
    Request["Incoming Claim Adjudication"]
    PrimaryLLM{"OpenRouter API Available?"}
    SecondaryLLM{"Groq Inference Available?"}
    TertiaryLLM{"Fireworks AI Available?"}
    HeuristicEngine["Deterministic Clinical Heuristic Engine<br/>(100% Guaranteed Uptime)"]

    Request --> PrimaryLLM
    PrimaryLLM -->|Yes| Verdict["Adjudication Verdict"]
    PrimaryLLM -->|HTTP 429 / Timeout| SecondaryLLM
    SecondaryLLM -->|Yes| Verdict
    SecondaryLLM -->|Rate Limit / Down| TertiaryLLM
    TertiaryLLM -->|Yes| Verdict
    TertiaryLLM -->|Exhausted / Offline| HeuristicEngine
    HeuristicEngine --> Verdict
```

- If external AI cloud APIs are unavailable, adjudication degrades automatically to deterministic heuristic evaluation based on CMS billing rules.
- If the Python ML microservice is unreachable, the Node gateway returns structured `502 Bad Gateway` error payloads with diagnostic details rather than crashing the gateway process.
- The standalone browser laboratory requires zero network calls, executing entirely offline on client hardware.

**Evidence:** `backend/node-api/src/server.ts`, `backend/node-api/src/routes/chat.ts`, `ml-service/app/main.py`, `Approach-3-Agentic-AI/app/main.py`, `Approch-1/webapp/app.py`, `frontend/src/App.tsx`, `submission/scripts/serve.py`.
