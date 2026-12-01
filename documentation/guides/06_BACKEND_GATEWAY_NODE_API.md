# Backend Gateway & Microservices Architecture (Node.js)

## 1. Architectural Role and Responsibilities

The Node.js API Gateway serves as the centralized orchestration layer and API proxy in the production stack.
- **Technology Stack:** Node.js 18+, Express, TypeScript (`tsc`), `tsx`
- **Working Directory:** `backend/node-api/`
- **Default Port:** `3000`
- **Configuration:** Managed via `.env` (with `process.loadEnvFile()` fallback)

```mermaid
flowchart TD
    Client["React Frontend (:5173)"]

    subgraph Node Gateway [Port 3000]
        Server["server.ts"]
        HealthRoute["/api/health (routes/health.ts)"]
        AuthRoute["/api/auth/* & /claims/my-history (routes/auth.ts)"]
        MLRoute["/api/ml, /api/dl & /api/results/* (routes/ml.ts)"]
        ChatRoute["/api/chat 3-Tier (routes/chat.ts)"]
        AgenticRoute["/agentic/predict :8020 + Fallback (predict.ts)"]
        ResultsAggregator["Static Benchmark Aggregator"]
    end

    subgraph Upstream Microservices
        FastAPI["Python ML Service (:8000)"]
        StandaloneAgentic["Standalone Agentic Service (:8020)"]
        DiskArtifacts["Evaluation Results on Disk<br/>Approch-1/ & Approch-2-DL/"]
    end

    Client -->|HTTP /api/health| HealthRoute
    Client -->|HTTP /api/ml/predict| MLRoute -->|Proxy POST :8000/predict/ml| FastAPI
    Client -->|HTTP /api/dl/predict| MLRoute -->|Proxy POST :8000/predict/dl| FastAPI
    Client -->|HTTP /api/results/*| ResultsAggregator -->|Read JSON| DiskArtifacts
    Client -->|HTTP /agentic/predict| AgenticRoute
    AgenticRoute -.->|Same Contract as Python (:8020)| StandaloneAgentic
    Client -->|HTTP /api/chat| ChatRoute
```

### Key Engineering Benefits of the Gateway Pattern
1. **Unified Security Boundary:** Shields upstream Python inference services from direct public internet exposure.
2. **Protocol & Path Normalization:** Maps client frontend REST patterns (`/api/ml/predict`, `/api/dl/predict`) to internal microservice query parameters and routes.
3. **Low-Latency Result Aggregation:** Serves static benchmark metrics (`model_results.json`, `*_metrics.json`) directly from cached disk artifacts in sub-millisecond time without incurring Python process overhead.
4. **Resilient Error Propagation:** Traps upstream connection timeouts and failures, returning standardized `502 Bad Gateway` JSON payloads to the UI instead of unhandled socket drops.

---

## 2. Server Configuration and Bootstrap (`src/server.ts`)

The server entry point handles environment initialization, global middleware, and route mounting:

> [!NOTE]
> **Superseded (verified 2026-11-11):** [`backend/node-api/src/env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) (`29` lines) is imported first by [`backend/node-api/src/server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) (`35` lines) so `process.env` is populated before route modules evaluate; `env.ts` calls `process.loadEnvFile(envPath)` across `['.env', '../../Approch-1/.env', '../../.env']` and exports `loadedEnvFiles`. `server.ts` restricts credentialed CORS via `allowedOrigins` (`http://127.0.0.1:5173`, `http://localhost:5173`, `http://127.0.0.1:4173`, `http://localhost:4173`), caps JSON payloads via `express.json({ limit: '1mb' })`, installs a typed `requestError: ErrorRequestHandler` returning structured `400` / `413` / `500` JSON `{ error }` payloads, and binds `app.listen(port, '127.0.0.1', ...)`. Additionally, [`src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines) and [`src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`221` lines) read `UNIFIED_WEBAPP_URL` (default `"http://127.0.0.1:8001"`), and `auth.ts` reads `SESSION_SECRET` (dev fallback `"iiitdwd-miniproject2-dev-secret"`) for standalone `scrypt` token signing when `:8001` is offline. The historical snippet below is preserved unchanged.

```typescript
try {
  process.loadEnvFile()
} catch {
  // .env file already loaded or optional
}

import express from 'express'
import cors from 'cors'
import { healthRouter } from './routes/health.js'
import agenticRouter from './agentic/predict.js'
import authRouter from './routes/auth.js'
import mlRouter from './routes/ml.js'
import chatRouter from './routes/chat.js'

const app = express()
const port = Number(process.env.PORT ?? 3000)

app.use(cors())
app.use(express.json())
app.use('/api/health', healthRouter)
app.use('/api', authRouter)
app.use('/api', mlRouter)
app.use('/api/chat', chatRouter)
app.use('/agentic', agenticRouter)
// Plus requestError JSON handler & app.listen(port, '127.0.0.1', ...)

app.listen(port, () => {
  console.log(`Node API listening on http://localhost:${port}`)
})
```

---

## 2B. Authentication & Claim History Proxy (`src/routes/auth.ts`)

[`backend/node-api/src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines) synchronizes cookie-backed user authentication between the React SPA (`:5173`) and the Unified Portal (`:8001`), while preserving standalone operation when `:8001` is stopped:
- **Primary Cookie Federation:** Forwards `Set-Cookie` headers (`forwardSetCookies`) and upstream `Cookie` headers against `UNIFIED_WEBAPP_URL` (`http://127.0.0.1:8001`) so `hf_session` cookies issued by `:8001` govern both portals seamlessly.
- **Standalone Fallback Store:** When `:8001` is unreachable, falls back to an `os.tmpdir()` JSON store (`iiitdwd_fraud_node_auth.json`) using salted `crypto.scryptSync` password hashing (`hashPassword`, `verifyPassword`) and 12-hour HMAC-SHA256 `node_hf_session` cookies signed with `SESSION_SECRET`.
- **Exposed Endpoints (`7`) & Guards:**
  - `POST /api/auth/demo`, `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
  - `POST /api/auth/save-evaluation`, `GET /api/claims/my-history` (also exports `recordNodeChatExchange` consumed by `chat.ts`)
  - `requireAuth` middleware gating `POST /api/ml/predict`, `POST /api/dl/predict`, and `POST /agentic/predict` (returning HTTP `401` when unauthenticated).

---

## 3. Machine Learning & Deep Learning Router (`src/routes/ml.ts`)

This module provides upstream reverse proxying and benchmark metrics delivery:

### 1. Deep Learning Prediction Proxy (`POST /api/dl/predict?model=...`)
- **Auth Guard:** Protected by `requireAuth` (`res.locals.user` via `:8001` `hf_session` or 12h HMAC-SHA256 `node_hf_session`; returns `401` if unauthenticated).
- **Query Parameter:** `model` (default: `"MLP"`, options: `"MLP"`, `"ResidualMLP"`, `"CNN1D"`, `"TabTransformer"`, `"Autoencoder"`).
- **Upstream Target:** `${ML_SERVICE_URL}/predict/dl?model=${model}` (default: `http://127.0.0.1:8000`).
- **Error Handling:** If the Python microservice is offline, returns HTTP 502 with `{ error: "Deep learning service unavailable", detail: ... }`.

### 2. Classical Machine Learning Proxy (`POST /api/ml/predict?model=...`)
- **Auth Guard:** Protected by `requireAuth` (returns `401` if unauthenticated). Also includes [`POST /api/auth/demo`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) in `auth.ts` (`467` lines) for localhost demo reviewer login via `:8001`.
- **Query Parameter:** `model` (default: `"RandomForest"`, options: `"LogisticRegression"`, `"RandomForest"`, `"XGBoost"`, `"SVM"`, `"GradientBoosting"`, `"DenseMLP"`).
- **Upstream Target:** `${ML_SERVICE_URL}/predict/ml?model=${model}`. (Also exposes `GET /api/results/cross-paradigm` summarizing `heldout_675` and `balanced_100` from `Approch-1/evaluation/cross_paradigm_validation.json` while stripping raw `records` arrays; returns `execution_status: "not run"` on `ENOENT` or `503` on parse error.)

### 3. Consolidated DL Benchmark Metrics (`GET /api/results/dl/all`)
Reads and merges the metric JSON files for all five deep learning architectures:
- `Approch-2-DL/results/mlp_metrics.json`
- `Approch-2-DL/results/residualmlp_metrics.json`
- `Approch-2-DL/results/cnn1d_metrics.json`
- `Approch-2-DL/results/tabtransformer_metrics.json`
- `Approch-2-DL/results/autoencoder_metrics.json`

### 4. Classical ML Benchmark Metrics (`GET /api/results/ml`)
Reads and serves verified classical evaluation metrics directly from:
- `Approch-1/evaluation/model_results.json`

---

## 4. Healthcare Chat Copilot Router (`src/routes/chat.ts`)

Provides conversational guidance for healthcare claim adjusters and fraud auditors across a 3-tier strategy:
- **Endpoint:** `POST /api/chat`
- **Request Body:** `{ message: string, history?: Array<{ role: "user" | "assistant", content: string }>, target?: string, claim_id?: string | null, claim_data?: object | null }`
- **Routing Strategy:**
  1. Proxies `:8001/api/chat` (forwarding cookies, `60s` timeout, passing through upstream `401`/`403`/`404`/`422` errors verbatim, filtering `history` to valid `{ role, content }` turns via `.slice(-10)`) for live Approaches 1–4 consensus + SQLite `user_chat_logs` persistence.
  2. Falls back to OpenRouter (`OPENROUTER_MODEL`, default `"openrouter/free"`, grounded via `measuredSummaries()` against saved test JSON metrics, `30s` timeout) or Google Gemini (`GEMINI_MODEL`, default `"gemini-3.5-flash-lite"`).
  3. Final deterministic fallback via `buildOfflineConsensus(cleanMsg, cleanTarget)` quoting saved Classical/DL test metrics.

---

## 5. Agentic Prediction Router (`src/agentic/predict.ts`)

Handles multi-agent orchestration requests (`181` lines):
- **Endpoint:** `POST /agentic/predict` (guarded by `requireAuth`, validating `claim_amount >= 0` [`400`], integer `patient_age` in `0..120` [`422`], and `patient_income >= 0` [`422`])
- **Request Body:** `ClaimPayload` (claim amount, patient age, income, claim type, provider specialty, optional cluster, submission method, diagnosis/procedure codes).
- **Response Body:** `AgentResponse` proxied from `http://127.0.0.1:8020/agentic/predict` (`served_by: "approach3-service-8020"`, forwarding upstream `4xx` verbatim) or computed in-process via 6-stage `evaluateClinicalRulesFallback` (`served_by: "node-fallback-rules"`, `model_name: "Approach-3-ClinicalRules-Fallback"`, `feature_count: 29`, `agent_id: "agent-node-parity"`, stages: `ingestion`, `validation`, `risk-scorer`, `xai-explainer`, `decision-policy`, `audit`), returning bounded fraud score (`min(0.05 + highHits*0.28 + medHits*0.14, 0.96)`) and clinical rule findings.

---

## 6. Shared TypeScript Schemas (`src/shared/schemas.ts`)

Defines strict type interfaces shared across gateway routes:

```typescript
export interface ClaimPayload {
  claim_amount: number
  patient_age: number
  patient_income: number
  claim_type: string
  provider_specialty: string
  cluster: number
  submission_method: string
  diagnosis_codes?: string[]
  procedure_codes?: string[]
}

export interface AuditTrailEntry {
  agent: string
  status?: string
  timestamp?: string
  score?: number
  details?: Record<string, unknown>
  [key: string]: unknown
}

export interface PredictionResult {
  prediction: string
  fraud_score: number
  model_name?: string
  feature_count?: number
  agent_id?: string
  audit_trail?: AuditTrailEntry[]
}
```

---

## 7. Build Verification & Development Scripts

The Node.js API Gateway is configured with clean npm scripts:
- **Development Mode:** `npm run dev` (starts the server with hot-reloading using `tsx watch src/server.ts`).
- **Production Build:** `npm run build` (runs `tsc` TypeScript compiler, outputting clean ES module JavaScript into `dist/`).
- **Production Launch:** `npm start` (executes `node dist/server.js`).

**Evidence:** `backend/node-api/src/env.ts`, `backend/node-api/src/server.ts`, `backend/node-api/src/routes/auth.ts`, `backend/node-api/src/routes/ml.ts`, `backend/node-api/src/routes/chat.ts`, `backend/node-api/src/agentic/predict.ts`.
