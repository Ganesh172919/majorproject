# 05 · Backend API Gateway: Express & TypeScript (`backend/node-api/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `25` non-`.md` files** (package manifests, TypeScript source files under `src/` & `shared/`, compiled ECMAScript artifacts under `dist/`) and linking to all **relocated directory `README.md` files** under [`documentation/readmes/backend/`](../readmes/backend/README.md).
>
> **Role & Architecture:** Port `:3000` Node.js / Express TypeScript Backend-for-Frontend (BFF) gateway. Acts as the primary API interface for the React SPA (`:5173`), coordinating calls to the FastAPI ML Microservice (`:8000`), the Standalone Agentic Service (`:8020`), and the Approach 1 Unified Clinical Portal (`:8001`) with automatic fallback stores when upstream Python microservices are offline.

---

## 1. Subsystem File Inventory & Directory Structure

| Subdirectory | Non-`.md` Files | Relocated `.md` Files | Responsibilities & Contents |
|---|---:|---:|---|
| `backend/` root | 0 | 1 README | Relocated `backend/README.md` |
| `backend/node-api/` root | 4 | 2 READMEs | `.env` (25 keys), `package.json`, `package-lock.json`, `tsconfig.json`; relocated `README.md`, `shared/README.md` |
| `backend/node-api/shared/` | 1 | 0 | `schemas.ts` (Shared TypeScript interfaces: `ClaimInput`, `AgentResponse`) |
| `backend/node-api/src/` | 12 | 7 READMEs | `env.ts`, `server.ts`, `agentic/predict.ts`, `routes/{health,auth,ml,chat}.ts`, `shared/schemas.ts`, and 4 `.gitkeep` markers |
| `backend/node-api/dist/` | 8 | 1 README | Compiled JavaScript artifacts mirroring `src/` (`env.js`, `server.js`, `agentic/predict.js`, `routes/{health,auth,ml,chat}.js`, `shared/schemas.js`) |
| **Total Subsystem** | **25** | **11** | **36 total files accounted for** |

---

## 2. Configuration, Dependencies & Environment Specifications

### `backend/node-api/.env` (`3,832` bytes · Git-Ignored)
- Contains the standard 25 environment variable declarations:
  - `UNIFIED_WEBAPP_URL`: URL of Approach 1 FastAPI portal (default: `http://127.0.0.1:8001`).
  - `ML_SERVICE_URL`: URL of ML/DL inference microservice (default: `http://127.0.0.1:8000`).
  - `AGENTIC_SERVICE_URL`: URL of standalone Agentic microservice (default: `http://127.0.0.1:8020`).
  - `SESSION_SECRET`: Secret key used for signing fallback HMAC session tokens.
  - LLM credentials: `OPENROUTER_*`, `GROQ_*`, `GEMINI_*`, `FIREWORKS_*`.

### `backend/node-api/package.json` (`511` bytes · `23` lines)
- Defines ESM package `"health-fraud-node-api"` (`v0.1.0`):
  - `"type": "module"`
  - Scripts:
    - `"dev"`: `"tsx watch src/server.ts"` (live-reloading TypeScript dev server)
    - `"start"`: `"tsx src/server.ts"`
    - `"build"`: `"tsc"` (compiles TypeScript to `dist/`)
  - Dependencies:
    - `express`: Lightweight web server framework
    - `cors`: Cross-Origin Resource Sharing middleware
    - `@google/generative-ai`: Google Gemini API client
  - Dev Dependencies:
    - `typescript`: TypeScript compiler (`^5.0.0`)
    - `tsx`: Fast TypeScript execution engine
    - `@types/express`, `@types/node`, `@types/cors`: Complete type definitions

### `backend/node-api/tsconfig.json` (`317` bytes · `14` lines)
- Compiler settings:
  - `"target": "ES2022"`
  - `"module": "NodeNext"`
  - `"moduleResolution": "NodeNext"`
  - `"rootDir": "src"`
  - `"outDir": "dist"`
  - `"strict": true`
  - `"esModuleInterop": true`
  - `"skipLibCheck": true`

---

## 3. Core TypeScript Source Architecture (`backend/node-api/src/`)

### `backend/node-api/src/env.ts` (`979` bytes · `29` lines)
- **Role:** Deterministic environment variable loader.
- Loads `.env` from local `backend/node-api/.env` and parent workspace root `mini-project/.env` prior to route and controller evaluation.
- Tracks loaded file paths in exported `loadedEnvFiles: string[]`.

### `backend/node-api/src/server.ts` (`1,829` bytes · `35` lines)
- **Role:** Express server initialization and route registration.
- Listens on `PORT = process.env.PORT || 3000`.
- Configures CORS:
  ```typescript
  app.use(cors({
    origin: ["http://localhost:5173", "http://127.0.0.1:5173"],
    credentials: true,
  }))
  ```
- Parses JSON request bodies with `express.json({ limit: "10mb" })`.
- Mounts 5 primary router trees:
  1. `app.use("/api/health", healthRouter)`
  2. `app.use("/api", mlRouter)`
  3. `app.use("/api", authRouter)`
  4. `app.use("/api/chat", chatRouter)`
  5. `app.use("/agentic", agenticRouter)`

### `backend/node-api/src/routes/health.ts` (`164` bytes · `7` lines)
- Exports `healthRouter` responding to `GET /api/health`.
- Returns readiness status: `{"status": "ok", "service": "node-api", "port": 3000}`.

### `backend/node-api/src/routes/auth.ts` (`16,881` bytes · `492` lines)
- **Role:** Dual-mode authentication gateway, session manager, and investigator history store.
- **Upstream Strategy:**
  1. **Primary Mode:** Forwards login, registration, and session verification requests to the Unified FastAPI Hub (`:8001`). Uses `forwardSetCookies` to ensure `hf_session` cookies are seamlessly shared across the React frontend and Port 8001.
  2. **Standalone Fallback Mode:** When Port 8001 is offline, switches gracefully to an in-memory & file-backed store at `path.join(os.tmpdir(), "iiitdwd_fraud_node_auth.json")`.
- **Security & Cryptography:**
  - `hashPassword(password, salt)`: Uses Node's built-in `crypto.scryptSync(password, salt, 64)`.
  - `verifyPassword(password, storedHash)`: Constant-time comparison using `crypto.timingSafeEqual` to thwart timing attacks.
  - `signFallbackToken(username)`: Generates base64url payload with timestamp and HMAC-SHA256 signature signed via `FALLBACK_SECRET`.
  - `verifyFallbackToken(token)`: Validates signature with `crypto.timingSafeEqual` and enforces 12-hour TTL (`FALLBACK_TOKEN_TTL_MS = 12 * 60 * 60 * 1000`).
- **Middleware:**
  - `requireAuth(req, res, next)`: Validates incoming cookies (either Port 8001 session token or Node fallback token). Rejects unauthorized requests with HTTP 401.
- **Exported Helper:**
  - `recordNodeChatExchange(username, targetScope, message, responses)`: Records chat history to the fallback store when Port 8001 is unreachable.
- **Exposed Endpoints (7 Routes):**
  1. `POST /api/auth/register`: Investigator registration.
  2. `POST /api/auth/login`: Account authentication setting session cookie.
  3. `POST /api/auth/demo`: Instant clinician demo account authentication.
  4. `POST /api/auth/logout`: Invalidates session and clears cookies.
  5. `GET /api/auth/me`: Returns current user profile.
  6. `POST /api/auth/save-evaluation`: Saves an inference or adjudication run to personal history.
  7. `GET /api/claims/my-history`: Returns user's saved investigation records.

### `backend/node-api/src/routes/ml.ts` (`14,883` bytes · `134` lines)
- **Role:** Protected inference proxy and empirical metrics provider.
- **Exposed Endpoints (6 Routes):**
  1. `POST /api/ml/predict`: Protected by `requireAuth`. Proxies classical claim prediction request to `ML_SERVICE_URL` (`http://127.0.0.1:8000/predict/classical`). Automatically persists evaluation record.
  2. `POST /api/dl/predict`: Protected by `requireAuth`. Proxies deep learning prediction request to `ML_SERVICE_URL` (`http://127.0.0.1:8000/predict/dl`). Automatically persists evaluation record.
  3. `GET /api/results/ml`: Reads and returns `Approch-1/evaluation/model_results.json` directly from the filesystem.
  4. `GET /api/results/dl`: Reads and returns `Approch-2-DL/results/{mlp,residualmlp,cnn1d,tabtransformer,autoencoder}_metrics.json`.
  5. `GET /api/results/benchmark`: Reads `Approch-1/evaluation/benchmark_comparison.json`.
  6. `GET /api/results/cross-paradigm`: Reads `Approch-1/evaluation/cross_paradigm_validation.json`.

### `backend/node-api/src/routes/chat.ts` (`9,472` bytes · `200+` lines)
- **Role:** Interactive multi-model Copilot chat orchestrator.
- **Capabilities:**
  - Supports targeted queries (`target: "ml" | "dl" | "agentic" | "all"`).
  - Forwards requests to Port 8001's `/api/chat` when online.
  - When Port 8001 is unavailable, executes `buildOfflineConsensus`:
    - Reads empirical benchmark metrics from `model_results.json` and DL metric files.
    - Formulates grounded domain answers explaining model trade-offs (e.g., explaining why TabTransformer achieved 100% recall while Random Forest achieved 98.8% accuracy).
    - Assembles multi-model consensus responses in structured GitHub-flavored Markdown.

### `backend/node-api/src/agentic/predict.ts` (`6,587` bytes · `150` lines)
- **Role:** Proxy to the standalone Agentic service on port `:8020`.
- Normalizes incoming claim JSON properties.
- Dispatches HTTP POST to `AGENTIC_SERVICE_URL = process.env.AGENTIC_SERVICE_URL || "http://127.0.0.1:8020/agentic"`.
- If the standalone service is unreachable, falls back to executing local heuristic risk rules to ensure zero downtime for clinicians.

### `backend/node-api/shared/schemas.ts` (`529` bytes · `24` lines)
- Defines shared TypeScript interfaces:
  - `ClaimInput`: Clinical input attributes.
  - `AuditStep`: Agent execution trace step.
  - `AgentResponse`: Microservice prediction and triage response.

---

## 4. Compiled Production Artifacts (`backend/node-api/dist/`)

The `dist/` directory holds compiled JavaScript ES2022 modules generated via `npm run build` (`tsc`):
- `dist/server.js`, `dist/env.js`
- `dist/routes/health.js`, `dist/routes/auth.js`, `dist/routes/ml.js`, `dist/routes/chat.js`
- `dist/agentic/predict.js`
- `dist/shared/schemas.js`

---

**Navigation:** [← 04 Approach 3 Agentic](04_APPROACH_3_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [06 Frontend Dashboard →](06_FRONTEND_FILES.md)
