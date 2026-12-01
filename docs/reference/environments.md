---
title: "Reference: Environments and Deployment Targets"
description: "Specifications, port maps, access controls, and data configurations across local development, unified demo, and submission environments."
quadrant: reference
audience: [developer, operator, evaluator]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["submission/START_DEMO.ps1", ".env", "backend/node-api/src/server.ts"]
---

# Reference: Environments and Deployment Targets

The platform is designed to run in three operational environments: Local Full-Stack Development, Unified Demonstration (Viva Mode), and the Standalone Laboratory.

---

## 1. Environment Comparison Matrix

| Dimension | Local Development | Unified Demo (Viva Mode) | Standalone Submission Lab |
|---|---|---|---|
| **Primary Script** | Independent terminal commands | `.\submission\START_DEMO.ps1` | `python submission/scripts/serve.py` |
| **Port Topology** | `:5173`, `:3000`, `:8000`, `:8020`, `:8001` | `:5173`, `:3000`, `:8000`, `:8001` | `:8080` (Single Port) |
| **Frontend Server** | Vite Dev Server (`npm run dev`) | Vite Dev Server (`:5173`) | Pre-built static assets via FastAPI |
| **API Gateway** | Node.js Express (`ts-node-dev`) | Node.js Express (`:3000`) | Direct FastAPI API (`:8080`) |
| **Datastore** | SQLite (`claims_decision.db`) | SQLite + Scrypt fallback | In-memory joblib models + preprocessors |
| **LLM Provider** | OpenRouter / Gemini / Heuristics | OpenRouter Free + Local Heuristics | Deterministic local models only |
| **Network Requirement** | Optional internet (for cloud LLMs) | Optional internet | 100% Offline (Air-gapped capable) |
| **Intended User** | Core development team | Faculty evaluators & examiners | External examiners, archive reviewers |

---

## 2. Environment Details

### 2.1 Local Development Environment

Used for iterative feature development, model retraining, and frontend component engineering.

- **Frontend:** React 19 SPA running on `http://127.0.0.1:5173` via Vite HMR.
- **Node API Gateway:** Express gateway on `http://127.0.0.1:3000` handling CORS, auth proxies, and route multiplexing.
- **ML Microservice:** FastAPI service on `http://127.0.0.1:8000` executing classical models and PyTorch networks.
- **Agentic AI Microservice:** FastAPI service on `http://127.0.0.1:8020` executing the 6-agent forensic pipeline.
- **Approach 1 Research Hub:** FastAPI service on `http://127.0.0.1:8001` managing SQLite database records and LLM reasoning.

### 2.2 Unified Demonstration Environment (`START_DEMO.ps1`)

The standard presentation mode for university examination and academic evaluation.

- **Launcher:** `.\submission\START_DEMO.ps1`
- **Execution Flow:**
  1. Performs preflight verification of Python 3.10+ and Node.js 18+.
  2. Spawns background worker processes bound strictly to `127.0.0.1`.
  3. Polls `/health` endpoints with exponential backoff until all microservices report ready.
  4. Launches default system browser directly to `http://127.0.0.1:5173`.
- **Safety Flags:** Enforces `ENABLE_DEMO_LOGIN=true` and `NODE_ENV=production` simulation.

### 2.3 Standalone Submission Laboratory (`:8080`)

A zero-dependency, self-contained evaluation package created for long-term archive inspection.

- **Launcher:** `python submission/scripts/serve.py`
- **Architecture:** A single lightweight FastAPI server that mounts the compiled static frontend (`frontend/dist`) and provides synchronous inference over 8 models (XGBoost, Random Forest, HistGradientBoosting, DenseMLP, SVM, CNN1D, ResidualMLP, MLP).
- **Zero-Dependency Guarantee:** Does not require Node.js, external internet access, or database setup.

---

## 3. Configuration Sources by Environment

```mermaid
flowchart TD
    subgraph Development
        DevEnv[".env / .env.example"] --> NodeGateway[Node API :3000]
        DevEnv --> MLService[ML Service :8000]
        DevEnv --> AgenticService[Agentic Service :8020]
        DevEnv --> HubService[Research Hub :8001]
    end

    subgraph Demonstration
        StartScript["submission/START_DEMO.ps1"] --> DemoEnv["Process Environment"]
        DemoEnv --> NodeGateway
        DemoEnv --> MLService
        DemoEnv --> HubService
    end

    subgraph StandaloneLab
        LabScript["submission/scripts/serve.py"] --> LabService[Standalone Lab :8080]
        LabService --> ModelRegistry["submission/models/"]
    end
```

**Evidence:** `submission/START_DEMO.ps1`, `backend/node-api/src/server.ts`, `submission/scripts/serve.py`
