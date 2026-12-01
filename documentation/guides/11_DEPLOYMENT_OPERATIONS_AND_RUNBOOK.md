# Production Operations, Deployment & Incident Runbook

## 1. Operational Overview & Service Supervision

The Health Insurance Fraud Intelligence Platform is designed for continuous operational availability in clinical adjudication settings. In production, the system consists of three co-dependent microservices communicating over loopback HTTP:

```mermaid
graph LR
    subgraph Client Access
        User["Hospital Billing Staff / Adjusters"]
    end

    subgraph Service Mesh
        React["React UI (:5173)"]
        Node["Node Gateway (:3000)"]
        FastAPI["Python ML Service (:8000)"]
    end

    User --> React --> Node --> FastAPI
```

---

## 2. Step-by-Step Production Launch Runbook

To start the full-stack system from scratch, execute the following commands in three separate terminal sessions:

### Terminal 1: Python FastAPI ML Microservice (Port 8000)
```powershell
# Navigate to project root
cd c:\Users\RAVIPRAKASH\mini-project

# Start FastAPI using the configured Python environment
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir ml-service
```
- **Healthy Log Output:**
  ```text
  INFO:     Started server process [PID]
  INFO:     Waiting for application startup.
  INFO:     Application startup complete.
  INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
  ```

### Terminal 2: Node.js Express API Gateway (Port 3000)
```powershell
# Navigate to backend gateway directory
cd c:\Users\RAVIPRAKASH\mini-project\backend\node-api

# Install dependencies (first time only)
npm install

# Start the gateway server
npm run dev
```
- **Healthy Log Output:**
  ```text
  Node API listening on http://localhost:3000
  Routes: /api/health | /api/auth/* | /api/claims/my-history | /api/dl/predict | /api/results/dl/all | /api/results/ml | /api/chat | /agentic/predict
  ```

### Terminal 3: React Frontend Application (Port 5173)
```powershell
# Navigate to frontend directory
cd c:\Users\RAVIPRAKASH\mini-project\frontend

# Install dependencies (first time only)
npm install

# Start Vite development server
npm run dev
```
- **Healthy Log Output:**
  ```text
  VITE v5.4.19  ready in 240 ms
  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ```

---

## 3. Health Checks & Liveness Probes

Automated monitoring agents or Kubernetes liveness probes can verify platform health using these endpoints:

| Service | Endpoint | Expected Status | Expected Response Structure |
|---|---|---|---|
| **Python ML Microservice** | `GET http://127.0.0.1:8000/health` | `200 OK` | `{"status": "ok"}` |
| **Node.js Gateway** | `GET http://127.0.0.1:3000/api/health` | `200 OK` | `{"status": "ok"}` |
| **React Web Server** | `GET http://127.0.0.1:5173/` | `200 OK` | HTML document containing `<div id="root"></div>` (Note: `submission/START_DEMO.ps1` launches the unified `:8001` Clinical Portal by default; pass `-IncludeLegacyStack` to view manual `:8000/:3000/:5173` launch commands.) |

---

## 4. End-to-End API Verification Script (PowerShell)

Run this automated test script from any PowerShell window to verify complete proxy chains, model inference, and audit trail generation:

```powershell
Write-Host "--- 1. Testing Gateway & ML Service Health ---" -ForegroundColor Cyan
Invoke-RestMethod "http://127.0.0.1:3000/api/health" | Format-List
Invoke-RestMethod "http://127.0.0.1:8000/health" | Format-List

$testClaim = @{
    ClaimAmount = 8500.0
    ClaimDate = "2024-08-12"
    PatientAge = 58
    PatientGender = "M"
    ProviderSpecialty = "Cardiology"
    PatientIncome = 45000.0
    PatientMaritalStatus = "Married"
    PatientEmploymentStatus = "Employed"
    ClaimType = "Inpatient"
    ClaimSubmissionMethod = "Online"
    Cluster = 2
} | ConvertTo-Json

Write-Host "--- 2. Testing Classical ML (RandomForest) ---" -ForegroundColor Cyan
Invoke-RestMethod "http://127.0.0.1:3000/api/ml/predict?model=RandomForest" `
    -Method POST -Body $testClaim -ContentType "application/json" | `
    Select-Object model_name, prediction, fraud_score, score_is_calibrated

Write-Host "--- 3. Testing Deep Learning (TabTransformer) ---" -ForegroundColor Cyan
Invoke-RestMethod "http://127.0.0.1:3000/api/dl/predict?model=TabTransformer" `
    -Method POST -Body $testClaim -ContentType "application/json" | `
    Select-Object model_name, prediction, fraud_score, feature_count

Write-Host "--- 4. Testing Deep Learning (Autoencoder) ---" -ForegroundColor Cyan
Invoke-RestMethod "http://127.0.0.1:3000/api/dl/predict?model=Autoencoder" `
    -Method POST -Body $testClaim -ContentType "application/json" | `
    Select-Object model_name, prediction, fraud_score, score_is_calibrated

$agenticClaim = @{
    claim_amount = 8500.0
    patient_age = 58
    patient_income = 45000.0
    claim_type = "Inpatient"
    provider_specialty = "Cardiology"
    cluster = 2
    submission_method = "Online"
} | ConvertTo-Json

Write-Host "--- 5. Testing Agentic AI Audit Trail ---" -ForegroundColor Cyan
$agenticRes = Invoke-RestMethod "http://127.0.0.1:3000/agentic/predict" `
    -Method POST -Body $agenticClaim -ContentType "application/json"
$agenticRes | Select-Object prediction, fraud_score, model_name, agent_id
$agenticRes.audit_trail | Format-Table -AutoSize
```

---

## 5. Performance, Throughput & Concurrency Benchmarks

1. **In-Memory ML/DL Batch Inference (`Approch-1/evaluation/benchmark_comparison.json`):**
   - Batch-amortized tabular inference runs sub-millisecond across cached models (`model_results.json` & `Approch-2-DL/results/*_metrics.json`): `LogisticRegression` (`0.0005 ms`), `DenseMLP` (`0.0032 ms`), `XGBoost` (`0.0066 ms`), `GradientBoosting` (`0.0099 ms`), `SVM` (`0.0784 ms`), `ResidualMLP` (`0.0013 ms`), `CNN1D` (`0.0044 ms`), `TabTransformer` (`0.1417 ms`). (Note: single-claim unbatched P95 HTTP/model invocation latency is higher than batch-amortized per-claim division.)
2. **End-to-End Full Adjudication Concurrency Test (`Approch-1/evaluation/concurrency_stress_test_results.json`):**
   - Executed via `Approch-1/scripts/stress_test_concurrency.py` against live `POST /api/evaluate` (6 Approach 1 models + 5 Approach 2 PyTorch models + Approach 3 Agentic synthesis + XAI + external LLM reasoning + SQLite WAL persistence) with **20 requests at concurrency level 10**:
   - **Success Rate:** `100.0%` (`20 / 20` succeeded, `0` failures, `sqlite_wal_integrity: true`)
   - **End-to-End Latency (including external LLM API round-trips):** Min `1,628.76 ms` | Mean `4,795.77 ms` | $p_{50}$ `4,376.31 ms` | $p_{90}$ `9,184.34 ms` | $p_{95}$ / $p_{99}$ `10,510.82 ms`
   - **End-to-End Throughput:** `1.11 RPS` (network-bound on external LLM reasoning).

---

## 6. Troubleshooting & Incident Runbook

### Incident 1: HTTP 502 Bad Gateway on `/api/ml/predict` or `/api/dl/predict`
- **Symptom:** React frontend displays "Deep learning service unavailable" or "ML service unavailable".
- **Root Cause:** The Python FastAPI microservice on port 8000 is either offline, crashed, or blocked by a local firewall.
- **Remediation:**
  1. Inspect Terminal 1 to check if Uvicorn exited.
  2. Test direct connectivity: `curl http://127.0.0.1:8000/health`.
  3. Verify port availability: `Get-NetTCPConnection -LocalPort 8000`.
  4. Relaunch the FastAPI service using the correct virtual environment.

### Incident 2: HTTP 503 "Model Checkpoint Not Found"
- **Symptom:** FastAPI returns HTTP 503 with details pointing to a missing `.joblib` or `.pt` path.
- **Root Cause:** Artifacts have not been generated or were placed in an incorrect directory.
- **Remediation:**
  - For Classical ML models: Run `python Approch-1/scripts/train_all_models.py`.
  - For Deep Learning checkpoints: Run `python Approch-2-DL/scripts/train_supervised.py`.

### Incident 3: Port Conflict (Port 3000, 8000, or 5173 Already in Use)
- **Symptom:** `EADDRINUSE` error or Uvicorn fails to bind socket.
- **Remediation:**
  ```powershell
  # Find process occupying the port (e.g. port 3000)
  Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess | Stop-Process -Force
  ```

### Incident 4: External LLM Rate Limit (HTTP 429) During Clinical Adjudication
- **Symptom:** OpenRouter returns HTTP 429 Too Many Requests.
- **Automatic Resolution:** `Approch-1/src/decision_model.py` automatically cascades down to Groq (`qwen/qwen3.8-27b`), Google Gemini (`gemini-3.5-flash-lite`), Fireworks (`gpt-oss-120b`), and ultimately the Clinical Heuristic Engine.
- **Manual Resolution:** Add fresh API keys to the rotation pool in `.env`.

---

## 7. Containerization Blueprint (Optional Docker Compose Reference)

Dockerfiles are not pre-bundled in this local checkout; for cloud or enterprise container deployment, the platform can be containerized with the following reference Docker Compose layout once service Dockerfiles are added:

```yaml
version: '3.8'

services:
  ml-service:
    build:
      context: .
      dockerfile: ml-service/Dockerfile
    ports:
      - "8000:8000"
    environment:
      - PORT=8000
    restart: unless-stopped

  gateway:
    build:
      context: ./backend/node-api
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    environment:
      - PORT=3000
      - ML_SERVICE_URL=http://ml-service:8000
    depends_on:
      - ml-service
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:80"
    depends_on:
      - gateway
    restart: unless-stopped
```
This guarantees fully isolated, reproducible container deployment across AWS, Azure, GCP, or on-premises hospital servers.

---

## 8. Environment Variable Reference (Code-Verified, Secrets Redacted)

All secrets must remain exclusively in untracked local `.env` files (`Approch-1/.env` is automatically probed by Node [`server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) across `['.env', '../../Approch-1/.env', '../Approch-1/.env']` and loaded by [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py)). Never commit secret keys to Git or Markdown documentation.

| Variable Name | Default / Bounds in Code | Source File(s) | Purpose |
|---|---|---|---|
| `DATABASE_PATH` | `"database/claims_decision.db"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Relative path to SQLite database under `Approch-1/` |
| `WEBAPP_HOST` | `"127.0.0.1"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Bind address for Unified Clinical Portal (`webapp.py`) |
| `WEBAPP_PORT` | `8001` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | HTTP port for Unified Clinical Portal (`:8001`) |
| `WEBAPP_DEBUG` | `"True"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | FastAPI reload/debug toggle |
| `SESSION_TTL_HOURS` | `12` (clamped `[0.25, 168.0]`) | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Server session and `hf_session` cookie lifetime in hours |
| `ENABLE_DEMO_LOGIN` | `"true"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Enables one-click localhost demo reviewer login |
| `DEMO_LOGIN_USERNAME` | `"dev_auditor"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Username used by `/api/auth/demo` |
| `OPENROUTER_API_KEY`, `OPENROUTER_FALLBACK_KEY`, `OPENROUTER_KEY_POOL` | `""` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) | OpenRouter credential(s) (secret; `OPENROUTER_KEY_POOL` is comma-separated) |
| `OPENROUTER_MODEL` | `"openrouter/free"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) | Primary OpenRouter router slug |
| `OPENROUTER_FALLBACK_MODEL` | `"nvidia/nemotron-3.5-lightning:free"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Secondary free OpenRouter model slug |
| `OPENROUTER_BASE_URL` | `"https://openrouter.ai/api/v1"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | OpenRouter OpenAI-compatible base URL |
| `OPENROUTER_ALLOW_PAID` | `"false"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Safety guard keeping OpenRouter requests on `:free` slugs |
| `GROQ_API_KEY`, `GROQ_KEY_POOL` | `""` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Groq API key(s) (secret) |
| `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `GROQ_BASE_URL` | `"qwen/qwen3.8-27b"`, `"openai/gpt-oss-120b"`, `"https://api.groq.com/openai/v1"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Groq model cascade and endpoint |
| `GEMINI_API_KEY`, `GEMINI_KEY_POOL` | `""` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) | Google Gemini API key(s) (secret) |
| `GEMINI_MODEL`, `GEMINI_BASE_URL` | `"gemini-3.5-flash-lite"`, `"https://generativelanguage.googleapis.com/v1beta/openai"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) | Gemini model (`config.py` and `chat.ts` default to `"gemini-3.5-flash-lite"`, whereas `Approch-1/.env.example` lists `gemini-2.0-flash`) |
| `FIREWORKS_API_KEY`, `FIREWORKS_KEY_POOL` | `""` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Fireworks AI API key(s) (secret) |
| `FIREWORKS_MODEL`, `FIREWORKS_BASE_URL` | `"accounts/fireworks/models/gpt-oss-120b"`, `"https://api.fireworks.ai/inference/v1"` | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Fireworks model and endpoint |
| `DECISION_MAX_KEYS_PER_PROVIDER` | `3` (clamped `[1, 6]`) | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Max pool keys retried per provider on HTTP `429`/`401` |
| `DECISION_REQUEST_TIMEOUT_SECONDS` | `25.0` (clamped `[0.5, 60.0]`) | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Per-provider socket inactivity limit |
| `DECISION_TOTAL_BUDGET_SECONDS` | `45.0` (clamped `[1.0, 90.0]`) | [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) | Total Tier-2 LLM cascade wall-time budget before heuristic fallback |
| `PORT` | `3000` | [`backend/node-api/src/server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) | Node.js Express BFF listening port |
| `UNIFIED_WEBAPP_URL` | `"http://127.0.0.1:8001"` | [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts), [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) | Upstream Approach 1 portal target for auth and chat proxying |
| `SESSION_SECRET` | `"iiitdwd-miniproject2-dev-secret"` (fallback) | [`backend/node-api/src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) | Signing secret for fallback local auth tokens when `:8001` is offline |
| `ML_SERVICE_URL` | `"http://127.0.0.1:8000"` | [`backend/node-api/src/routes/ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) | FastAPI ML/DL microservice URL (`:8000`) |
| `AGENTIC_HOST` | `"127.0.0.1"` | [`Approach-3-Agentic-AI/run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) | Loopback bind host for standalone Approach 3 FastAPI service (`run_agentic.py`) |
| `AGENTIC_PORT` | `"8020"` | [`Approach-3-Agentic-AI/run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) | Listening port for standalone Approach 3 FastAPI service (`:8020`) |
| `AGENTIC_SERVICE_URL` | `"http://127.0.0.1:8020"` | [`backend/node-api/src/agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) | Upstream Approach 3 FastAPI service URL (`:8020`) |
| `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON`, `PRESENTATION_SKILL_DIR` | *(Required for `.mjs` builder)* | [`submission/scripts/build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs) | Paths to bundled `@oai/artifact-tool` `node_modules`, Python executable, and presentation validator tools |
| `PRESENTATION_OUTPUT` | `"submission/deliverables/Presentation.pptx"` | [`submission/scripts/build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs) | Optional non-overwriting output path passed to `finalizePresentation()` |
| `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `OPENBLAS_NUM_THREADS` | `'2'` | [`submission/START_DEMO.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/START_DEMO.ps1) | Bounds native BLAS/OpenMP CPU thread pools so small tabular inference keeps the demo server responsive |

**Evidence:** `Approch-1/src/config.py`, `Approch-1/.env.example`, `backend/node-api/src/env.ts`, `backend/node-api/src/server.ts`, `backend/node-api/src/routes/auth.ts`, `backend/node-api/src/routes/chat.ts`, `backend/node-api/src/routes/ml.ts`, `backend/node-api/src/agentic/predict.ts`, `Approach-3-Agentic-AI/run_agentic.py`, `submission/scripts/build_presentation.mjs`, `submission/START_DEMO.ps1`, `Approch-1/scripts/test_auth_and_chat.py`, `Approch-1/scripts/test_openrouter.py`, `Approch-1/scripts/test_live_server.py`.

---

## 9. Latest Verified Validation Suites (`Approch-1/scripts/` & `evaluation/`)

All regression and resilience verification checks documented in the repository can be run against isolated fixtures or a live `:8001` portal:

| Suite Script | Artifact Report | Scope & Latest Verified Result |
| :--- | :--- | :--- |
| [`Approch-1/scripts/test_auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_auth_and_chat.py) | [`Approch-1/evaluation/auth_chat_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/auth_chat_validation.json) | `18/18` unittest checks passed (`0` failures, `0` errors, `0` live provider calls, isolated API fixtures): PBKDF2 login/register, `HttpOnly`/`Secure` session cookies, brute-force throttling, localhost demo flag, hashed expiring tokens, private claim ownership enforcement, and offline grounded chat. |
| [`Approch-1/scripts/test_openrouter.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_openrouter.py) | [`Approch-1/evaluation/decision_provider_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/decision_provider_validation.json) | `22/22` offline unit checks passed (`0` failures, `0` errors) covering free-slug locking, paid-slug blocking, HTTP `429` key rotation, timeout/cooldown circuit breaking, `<think>` stripping, reasoning-only content rejection, and label-stripped prompts. Latest `--live` probe (`2026-11-11T04:54:41Z`, JSON mode, `2400`-token limit, `25s` timeout) verified HTTP `429` local-policy fallback (`ESCALATED_TO_SIU`), while earlier `2026-11-11T02:58:26Z` history entry recorded live OpenRouter pass (`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`, `9.65s`). |
| [`Approch-1/scripts/test_live_server.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_live_server.py) | [`Approch-1/evaluation/live_system_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/live_system_validation.json) | `40/40` live `:8001` HTTP probes passed (`2026-11-11T04:50:52Z`), spanning auth route gates, malformed payload rejections (`Infinity`, `NaN`, `-1` age, invalid dates/specialties, leaky columns), 2-row vectorized portfolio scoring, grounded 4-approach chat, live `groq` (`qwen/qwen3.8-27b`) and `gemini` (`gemini-3.5-flash-lite`) decision calls, and `12` clinical/fraud end-to-end scenarios. |
