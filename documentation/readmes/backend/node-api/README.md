# Backend API Gateway Service (`backend/node-api/`)

> **Service Type:** Microservices API Gateway & Reverse Proxy  
> **Framework:** Node.js 18+ · Express · TypeScript (`tsx` / `tsc`)  
> **Default Port:** `3000` (Configured via `PORT` environment variable)  
> **Upstream Services:** Python ML Service (`http://127.0.0.1:8000`), Standalone Agentic Service (`http://127.0.0.1:8020`, with 6-stage deterministic fallback), and Unified Clinical Portal (`http://127.0.0.1:8001` for `/api/auth/*`, `/api/claims/my-history`, and `/api/chat`)

---

## 1. Architectural Purpose and Gateway Responsibilities

The Node.js API Gateway acts as the secure entry point for all browser-facing traffic originating from the React frontend (`http://localhost:5173`). It abstracts upstream microservice topologies, validates request boundaries, manages reverse-proxy routing, aggregates static benchmark metrics from disk, and powers the conversational AI copilot.

```mermaid
flowchart TD
    Client["React Frontend (:5173)"]

    subgraph Node Gateway [Express @ Port 3000]
        Server["server.ts (Express App)"]
        Cors["CORS, JSON Error Middleware & Multi-.env"]
        HealthRoute["/api/health (routes/health.ts)"]
        AuthRoute["/api/auth/* & /api/claims/my-history (routes/auth.ts)"]
        MLRoute["/api/ml, /api/dl & /api/results/* (routes/ml.ts)"]
        ChatRoute["/api/chat 3-Tier Router (routes/chat.ts)"]
        AgenticRoute["/agentic/predict & 6-Stage Fallback (agentic/predict.ts)"]
    end

    subgraph Upstream Microservices
        FastAPI["Python ML Microservice (:8000)"]
        AgenticFastAPI["Python Agentic Service (:8020)"]
        UnifiedPortal["Unified Clinical Portal (:8001)"]
        DiskArtifacts["Static Benchmark JSONs (Approch-1/ & Approch-2-DL/)"]
    end

    Client -->|HTTP Requests| Cors --> Server
    Server --> HealthRoute
    Server --> AuthRoute
    Server --> MLRoute
    Server --> ChatRoute
    Server --> AgenticRoute

    AuthRoute -->|Proxy Cookies & Fallback| UnifiedPortal
    ChatRoute -->|Tier 1 /api/chat| UnifiedPortal
    MLRoute -->|Proxy POST :8000/predict/ml| FastAPI
    MLRoute -->|Proxy POST :8000/predict/dl| FastAPI
    MLRoute -->|Read JSON| DiskArtifacts
    AgenticRoute -->|Proxy or Fallback| AgenticFastAPI
```

---

## 2. File-by-File Technical Directory Reference

### Core Server & Gateway Architecture
- [`package.json`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/package.json):
  - Defines project dependencies: `express`, `cors`, `dotenv`.
  - Development tools: `typescript`, `@types/express`, `@types/node`, `@types/cors`, `tsx`.
  - Scripts:
    - `npm run dev`: Hot-reloading development server powered by `tsx watch src/server.ts`.
    - `npm run build`: Compiles TypeScript source files via `tsc` into `dist/`.
    - `npm start`: Runs the compiled production server `node dist/server.js`.
- [`tsconfig.json`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/tsconfig.json):
  - Strict TypeScript compiler options target `ESNext` and `NodeNext` module resolution.
- [`.env`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/.env):
  - Environment variables defining `PORT=3000`, `ML_SERVICE_URL=http://127.0.0.1:8000`, and LLM keys.
- [`src/env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) (29 lines):
  - Imported first by `src/server.ts` before route modules evaluate; probes `node-api/.env`, `../../Approch-1/.env`, and `../../.env` via `process.loadEnvFile()` and exports `loadedEnvFiles`.
- [`src/server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) (35 lines):
  - Imports `{ loadedEnvFiles } from './env.js'` first, initializes Express (`express.json({ limit: '1mb' })`), and applies credentialed CORS allowlist (`allowedOrigins` for `127.0.0.1`/`localhost` on ports `5173` and `4173`).
  - Mounts routers and middleware:
    - `/api/health` $\rightarrow$ `healthRouter`
    - `/api` $\rightarrow$ `authRouter` (`/api/auth/{demo,register,login,logout,me,save-evaluation}`, `/api/claims/my-history`, plus `requireAuth` guard; proxies `:8001` with `os.tmpdir()` `scrypt` + 12h HMAC-SHA256 `node_hf_session` fallback)
    - `/api` $\rightarrow$ `mlRouter` (`requireAuth`-guarded `POST /api/dl/predict`, `POST /api/ml/predict` incl. `DenseMLP`, `GET /api/results/dl`, `/api/results/dl/all`, `/api/results/ml`, `GET /api/results/cross-paradigm`)
    - `/api/chat` $\rightarrow$ `chatRouter` (3-tier: `:8001/api/chat` with `4xx` pass-through $\rightarrow$ OpenRouter `openrouter/free` / Gemini `gemini-3.5-flash-lite` $\rightarrow$ `buildOfflineConsensus` quoted from saved test metrics)
    - `/agentic` $\rightarrow$ `agenticRouter` (`requireAuth`-guarded `POST /agentic/predict` proxying `:8020` with `4xx` pass-through and 6-stage `evaluateClinicalRulesFallback`, `served_by` provenance)
    - `requestError` JSON error middleware (`400`/`413`/`500`) and `src/env.ts` pre-import `.env` loading (`.env`, `../../Approch-1/.env`, `../../.env`)
  - Binds HTTP listener to `127.0.0.1:3000`.

### Route Handlers & Microservice Proxies
- [`src/routes/health.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/health.ts):
  - Exposes `GET /api/health`.
  - Returns gateway status (`"ok"`), uptime in seconds, ISO timestamp, and Node.js process memory metrics (`rss`, `heapTotal`, `heapUsed`).
- [`src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines):
  - Exposes `POST /api/auth/demo`, `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `POST /api/auth/save-evaluation`, `GET /api/claims/my-history`, `requireAuth` middleware, and `recordNodeChatExchange`.
  - Proxies authentication and cookie headers (`forwardSetCookies`) to Unified Portal `:8001` (`UNIFIED_WEBAPP_URL`) so React (`:5173`) and Port `8001` share `hf_session` cookies; when `:8001` is offline, falls back cleanly to an `os.tmpdir()` JSON store (`scrypt` salted password hashing + 12h HMAC-SHA256 `node_hf_session` cookies signed with `SESSION_SECRET`).
- [`src/routes/ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) (`134` lines):
  - **DL Proxy (`POST /api/dl/predict`):** Protected by `requireAuth`; forwards claim payload to `${ML_SERVICE_URL}/predict/dl?model=${model}`. Handles upstream errors gracefully, returning HTTP 502 with `{ error: "Deep learning service unavailable", detail: ... }`.
  - **Classical ML Proxy (`POST /api/ml/predict`):** Protected by `requireAuth`; forwards claim payload to `${ML_SERVICE_URL}/predict/ml?model=${model}` (all 6 models incl. `DenseMLP`).
  - **Consolidated DL Results (`GET /api/results/dl/all`):** Reads and combines metrics from `Approch-2-DL/results/` (`mlp_metrics.json`, `residualmlp_metrics.json`, `cnn1d_metrics.json`, `tabtransformer_metrics.json`, `autoencoder_metrics.json`).
  - **Single DL Model Result (`GET /api/results/dl?model=...`):** Returns specific architecture metrics.
  - **Classical ML Results (`GET /api/results/ml`):** Reads and serves verified classical evaluation benchmarks directly from `Approch-1/evaluation/model_results.json`.
  - **Cross-Paradigm Validation (`GET /api/results/cross-paradigm`):** Summarizes `heldout_675` and `balanced_100` cohort metrics from `Approch-1/evaluation/cross_paradigm_validation.json` (stripping raw per-claim `records` arrays; returns `execution_status: "not run"` if missing).
- [`src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`221` lines):
  - Exposes `POST /api/chat`.
  - Healthcare fraud auditor copilot endpoint (`{ message, history?, target?, claim_id?, claim_data? }`) implementing a 3-tier routing cascade: (1) `:8001/api/chat` with forwarded cookies & verbatim `4xx` pass-through, (2) OpenRouter `openrouter/free` / Gemini `gemini-3.5-flash-lite` grounded in saved metrics (`measuredSummaries`), and (3) deterministic offline consensus (`buildOfflineConsensus`) persisted via `recordNodeChatExchange`.
- [`src/agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`181` lines):
  - Exposes `POST /agentic/predict` (protected by `requireAuth`).
  - Validates claim payload and generates the 4-stage audit trail (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`), ensuring zero-downtime execution even when the standalone Python agentic service is offline. *(Expanded in `v0.2.0`: proxies Python `:8020/agentic/predict` with `4xx` pass-through, or executes the 6-stage `evaluateClinicalRulesFallback` — `ingestion`, `validation`, `risk-scorer`, `xai-explainer`, `decision-policy`, `audit` — annotating `served_by`.)*
- [`src/shared/schemas.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/shared/schemas.ts):
  - Shared TypeScript interfaces for `ClaimPayload`, `AuditTrailEntry`, and `PredictionResult`.

---

## 3. Operational Guide & Build Commands

### Running in Development Mode
```powershell
cd backend\node-api
npm install
npm run dev
```

### Running in Production Mode
```powershell
cd backend\node-api
npm run build
npm start
```

### Health Verification
```powershell
curl http://127.0.0.1:3000/api/health
```

---

> **Evidence (Verified 2026-11-11):** Inspected [`src/env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) (`29` lines), [`src/server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) (`35` lines), [`src/routes/health.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/health.ts) (`7` lines), [`src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines), [`src/routes/ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) (`134` lines), [`src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`221` lines), [`src/agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`181` lines), and [`src/shared/schemas.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/shared/schemas.ts) (`25` lines).

---

<details>
<summary>Original Baseline Skeleton README (Superseded — preserved intact)</summary>

> **Superseded (verified 2026-11-11):** All ML/DL proxies, auth routes, 3-tier chat routing, cross-paradigm results aggregation, and agentic prediction fallback are now implemented as documented above.

# Node.js API

Browser-facing API gateway skeleton for Mini-Project 2.

## Current status

Only the health endpoint is implemented:

```text
GET /api/health
```

Expected response:

```json
{"status":"ok"}
```

Prediction, model orchestration, authentication, persistence, and Python-service integration are intentionally not implemented yet.

## Run

From the repository root:

```powershell
Push-Location backend/node-api
npm install
npm run build
npm start
Pop-Location
```

The default port is `3000`; set `PORT` to override it.

</details>
