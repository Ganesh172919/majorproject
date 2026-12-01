# Backend Microservices & API Gateway (`backend/`)

## 1. Directory Overview & Architecture

The `backend/` directory houses the server-side API Gateway components that interface between the client browser applications and upstream machine learning inference services.

```mermaid
flowchart LR
    Browser["React Frontend (:5173)"] --> Gateway["node-api/ (Express Gateway @ :3000)"]
    Gateway --> PythonML["Python FastAPI ML Service (:8000)"]
    Gateway --> AgenticPy["Python Agentic Service (:8001)"]
```

---

## 2. Subdirectories & Components

### `node-api/` (Active Express Gateway)
- **Framework:** Node.js 18+, Express, TypeScript (`tsx` / `tsc`).
- **Primary Role:** Main production API gateway listening on port `3000`.
- **Key Modules:**
  - `src/server.ts`: Server initialization, CORS policy, router mounting.
  - `src/routes/health.ts`: Gateway health check endpoint (`GET /api/health`).
  - `src/routes/ml.ts`: ML inference proxy (`POST /api/ml/predict`, `POST /api/dl/predict`) and disk results aggregator (`GET /api/results/dl/all`, `GET /api/results/ml`).
  - `src/routes/chat.ts`: Healthcare claims auditor copilot chat endpoint (`POST /api/chat`).
  - `src/agentic/predict.ts`: Multi-agent forensic chain-of-custody router (`POST /agentic/predict`).
  - `src/shared/schemas.ts`: Shared TypeScript interfaces and contracts.

For complete documentation on running, configuring, and building the gateway, see [**`backend/node-api/README.md`**](node-api/README.md).
