# Backend Detailed File-by-File Technical Specification (`backend/node-api/`)

> **Directory Scope:** `backend/node-api/` (all `18` non-`node_modules` / non-`dist` files across root configs, `src/`, `shared/`, and placeholder directories)  
> **Runtime Stack:** Node.js `18+` + Express (`"type": "module"`) + TypeScript (`NodeNext`) + `@google/generative-ai` (`^0.24.1`) on port `3000`.

---

## 1. Root Configuration, Lockfiles & Documentation (`backend/node-api/`)

### [`backend/node-api/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/backend/node-api/README.md)
- **Production Role:** Service manual documenting gateway environment setup, route contracts (`/api/*` and `/agentic/predict`), upstream FastAPI dependency (`:8000`), and `npm run build` verification.

### [`backend/node-api/package.json`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/package.json) (`511` B) & [`package-lock.json`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/package-lock.json) (`66,496` B)
- **Module Type:** `"type": "module"` (native ES module resolution).
- **Production Dependencies:** `express` (`latest`), `cors` (`^2.8.6`), `@google/generative-ai` (`^0.24.1`).
- **Dev Dependencies:** `typescript` (`latest`), `tsx` (`latest`), `@types/express`, `@types/cors`, `@types/node`.
- **NPM Scripts:** `dev` (`tsx watch src/server.ts`), `build` (`tsc`), `start` (`tsx src/server.ts`). `package-lock.json` locks exact npm dependency trees for reproducible builds.

### [`backend/node-api/tsconfig.json`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/tsconfig.json) (`317` B)
- **Production Role:** TypeScript compiler settings (`target: "ES2022"`, `module: "NodeNext"`, `moduleResolution: "NodeNext"`, `rootDir: "./src"`, `outDir: "./dist"`, `strict: true`) enforcing strict ES module import hygiene across compiled JS artifacts.

### [`backend/node-api/.env`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/.env) (`3,827` B)
- **Production Role:** Local environment configuration read by `process.loadEnvFile()` in `src/server.ts`, supplying gateway `PORT` (defaults to `3000`), `ML_SERVICE_URL` (defaults to `http://127.0.0.1:8000`), and LLM provider keys (`GEMINI_API_KEY`, etc.). Never commit secrets or echo values in responses.

---

## 2. Server Entry Point, Routers & Contracts (`backend/node-api/src/`, `shared/`)

### [`src/env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) (`29` lines)
- **Exports:** `loadedEnvFiles`.
- **Production Role:** Imported first by `src/server.ts` so `process.env` is populated before route modules evaluate; probes `node-api/.env`, `../../Approch-1/.env`, and `../../.env` via `process.loadEnvFile()`.

### [`src/server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) (`35` lines; earlier `27` lines / `789` B)
- **Production Role:** Express application bootstrapper and HTTP lifecycle entry point.
- **Execution Flow:**
  1. Imports `{ loadedEnvFiles } from './env.js'` first (shell variables win over `.env` files).
  2. Instantiates `const app = express()`, enforces `allowedOrigins` credentialed CORS (`127.0.0.1`/`localhost` ports `5173`, `4173`) + `express.json({ limit: '1mb' })`, and registers `requestError` JSON error middleware (`400`/`413`/`500`).
  3. Mounts modular routers:
     - `/api/health` $\rightarrow$ `healthRouter` (`routes/health.ts`)
     - `/api` $\rightarrow$ `authRouter` (`routes/auth.ts`: `/auth/{demo,register,login,logout,me,save-evaluation}`, `/claims/my-history`, `requireAuth`)
     - `/api` $\rightarrow$ `mlRouter` (`routes/ml.ts`: `requireAuth`-guarded `/ml/predict` incl. `DenseMLP`, `/dl/predict`, `/results/*` incl. `/results/cross-paradigm`)
     - `/api/chat` $\rightarrow$ `chatRouter` (`routes/chat.ts`: 3-tier `:8001` with `4xx` pass-through $\rightarrow$ OpenRouter `"openrouter/free"` / Gemini `"gemini-3.5-flash-lite"` $\rightarrow$ `buildOfflineConsensus`)
     - `/agentic` $\rightarrow$ `agenticRouter` (`agentic/predict.ts`: `requireAuth`-guarded `:8020` proxy with `4xx` pass-through + 6-stage `evaluateClinicalRulesFallback`, `served_by`)
  4. Listens on `http://127.0.0.1:${Number(process.env.PORT ?? 3000)}`.

### [`src/routes/health.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/health.ts) (`164` B, `7` lines)
- **Exports:** `healthRouter`.
- **Endpoint:** `GET /api/health/` returns HTTP `200 OK` with JSON body `{"status": "ok"}` for frontend `useApiHealth()` polling and process supervision.

### [`src/routes/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines; earlier `14,240` B / `423` lines)
- **Exports:** `SavedEvaluationItem`, `recordNodeChatExchange()`, `requireAuth()` Express middleware, default router.
- **Production Role:** Proxies `/api/auth/demo`, `/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`, `/api/auth/save-evaluation`, and `/api/claims/my-history` to `:8001` (forwarding `hf_session` cookies), falling back to a local `os.tmpdir()` `scrypt` JSON store (`iiitdwd_fraud_node_auth.json`) with 12h HMAC-SHA256 `node_hf_session` cookies (`crypto.timingSafeEqual`) when `:8001` is offline.

### [`src/routes/ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) (`134` lines; earlier `5,303` B / `133` lines)
- **Production & Research Role:** Reverse-proxy router (`requireAuth`-guarded on prediction routes) bridging browser requests to FastAPI `:8000` and serving verified empirical evaluation artifacts directly from disk (`PROJECT_ROOT = path.resolve(__dirname, "../../../../")`).
- **Endpoints & Failure Contracts:**
  1. `POST /api/dl/predict?model=<name>` (default `"MLP"`): `requireAuth`-protected; forwards JSON payload to `${ML_SERVICE_URL}/predict/dl?model=${encodeURIComponent(model)}`. Propagates non-2xx upstream status codes (`422`, `503`) verbatim; returns HTTP `502 Bad Gateway` (`{ error: "Deep learning service unavailable", detail }`) if FastAPI is unreachable.
  2. `POST /api/ml/predict?model=<name>` (default `"RandomForest"`, supports `DenseMLP`): `requireAuth`-protected; proxies to `${ML_SERVICE_URL}/predict/ml?model=${encodeURIComponent(model)}`, returning `502` (`{ error: "ML service unavailable", detail }`) on transport errors.
  3. `GET /api/results/dl/all`: Reads and consolidates all 5 JSON benchmark files in `Approch-2-DL/results/` (`mlp_metrics.json`, `residualmlp_metrics.json`, `cnn1d_metrics.json`, `tabtransformer_metrics.json`, `autoencoder_metrics.json`), gracefully skipping missing files.
  4. `GET /api/results/dl?model=<key>` (default `"mlp"`): Serves single architecture benchmark JSON (`404` if missing).
  5. `GET /api/results/ml`: Reads and serves `Approch-1/evaluation/model_results.json` directly from disk.
  6. `GET /api/results/cross-paradigm`: Serves `heldout_675` and `balanced_100` summaries from `Approch-1/evaluation/cross_paradigm_validation.json` (stripping heavy `records` arrays; returns `{ cohorts: {}, execution_status: 'not run' }` on `ENOENT`, or `503` on parse failure).

> **Superseded / Expanded (verified 2026-11-11):** [`src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`221` lines; earlier `7,047` B / `173` lines) now implements a 3-tier routing cascade (`:8001/api/chat` with `4xx` pass-through and `60s` timeout $\rightarrow$ OpenRouter `OPENROUTER_MODEL` defaulting to `"openrouter/free"` with `measuredSummaries()` grounding / Gemini `GEMINI_MODEL` defaulting to `"gemini-3.5-flash-lite"` $\rightarrow$ deterministic `buildOfflineConsensus`), and [`src/agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`181` lines; earlier `5,725` B / `167` lines) guards `POST /agentic/predict` with `requireAuth`, validates claim numerics (`400`/`422`), proxies `http://127.0.0.1:8020/agentic/predict` (`served_by: "approach3-service-8020"`, forwarding `4xx` verbatim), and falls back (`served_by: "node-fallback-rules"`) to a **6-stage** deterministic `evaluateClinicalRulesFallback` parity engine (`model_name: "Approach-3-ClinicalRules-Fallback"`, `feature_count: 29`, `agent_id: "agent-node-parity"`, `min(0.05 + highHits*0.28 + medHits*0.14, 0.96)`). Legacy details are retained below for history.

### [`src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`1,240` B, `37` lines)
- **Production Role:** Conversational Fraud Intelligence Assistant endpoint (`POST /api/chat/`).
- **Integration & Contract:**
  - Instantiates `GoogleGenerativeAI(process.env.GEMINI_API_KEY)` targeting `gemini-2.0-flash`.
  - Accepts `{ message: string, history?: Array<{ role: string, content: string }> }`.
  - Supplies a domain-grounded clinical fraud advisor system instruction and returns `{ reply: string }`. Handles missing API key or upstream failure with HTTP error responses handled cleanly by `<ChatBox />`.

### [`src/agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`1,363` B, `39` lines)
- **Production & Research Role:** In-process deterministic TypeScript 4-stage Agentic AI evaluator (`POST /agentic/predict`).
- **Mathematical Risk Rule & Output Contract:**
  - Casts `req.body` as `ClaimInput`.
  - Computes bounded risk score:
    $$\text{score} = \min\big(\max(0.01 \cdot \text{claim\_amount} + 0.005 \cdot \text{patient\_age} - 2.0,\, 0),\, 1\big)$$
  - Assigns `"Fraud"` if `score > 0.5` else `"Legitimate"`.
  - Emits `AgentResponse` (`model_name: "AgenticEnsemble-v1"`, `feature_count: 9`, `agent_id: "agent-chain-001"`) with a 4-stage timestamped `audit_trail`: `ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer`.

### [`src/shared/schemas.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/shared/schemas.ts) (`529` B, `25` lines) & [`shared/schemas.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/shared/schemas.ts) (`527` B, `25` lines)
- **Exports:** `ClaimInput`, `AgentResponse`.
- **Production Role:** `src/shared/schemas.ts` is the active compiled contract (`dist/shared/schemas.js`), while `backend/node-api/shared/schemas.ts` is an identical `25`-line root-level mirror maintained outside `src/` (`rootDir`). `ClaimInput` specifies `claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`, plus optional `diagnosis_codes` / `procedure_codes`; `AgentResponse` types the `audit_trail` objects (`agent`, `status`, `timestamp`, `details?`).

### Folder Documentation Files (`src/README.md`, `src/routes/README.md`, `src/agentic/README.md`, `src/shared/README.md`)
- Document internal module routing conventions, error propagation boundaries, and shared schema synchronization across `backend/node-api/src/`.

---

## 3. Reserved Architecture Directory Placeholders (`src/**/.gitkeep`)

Preserve clean empty directory structures in Git for planned enterprise extraction without altering current runtime imports:
- [`src/controllers/.gitkeep`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/controllers/.gitkeep): Reserved for separating HTTP controller handlers from Express route declarations.
- [`src/middleware/.gitkeep`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/middleware/.gitkeep): Reserved for request logging, rate limiting, and JWT/session verification middleware.
- [`src/schemas/.gitkeep`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/schemas/.gitkeep): Reserved for runtime request-body validators (e.g., Zod schemas).
- [`src/services/.gitkeep`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/services/.gitkeep): Reserved for upstream FastAPI HTTP clients and retry wrappers.

**Evidence:** `backend/node-api/src/env.ts`, `backend/node-api/src/server.ts`, `backend/node-api/src/routes/auth.ts`, `backend/node-api/src/routes/ml.ts`, `backend/node-api/src/routes/chat.ts`, `backend/node-api/src/agentic/predict.ts`.
