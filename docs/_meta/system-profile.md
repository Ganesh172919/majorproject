# System Profile: Health Insurance Fraud Intelligence Platform

**Date:** 2026-11-11  
**Repository Root:** `c:\Users\RAVIPRAKASH\mini-project`  
**Academic Context:** IIIT Dharwad B.Tech Mini-Project 2 (DSAI) — 6th Semester  
**Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
**Student Authors:** J. Ganesh (`23BDS024`), M. Jagadeshwar (`23BDS033`), B. Varshith (`23BDS011`)

---

## 1. Languages and Runtimes

| Component | Language / Runtime | Primary Manifest | Minimum Version |
|---|---|---|---|
| Approach 1 (Classical ML & Portal) | Python | `Approch-1/requirements.txt` | Python 3.10+ (tested 3.15) |
| Approach 2 (Deep Learning) | Python / PyTorch | `Approch-2-DL/scripts/requirements.txt` | Python 3.10+, PyTorch 2.0+ |
| Approach 3 (Agentic AI) | Python / FastAPI | `Approach-3-Agentic-AI/requirements.txt` | Python 3.10+, FastAPI 0.115+ |
| Backend API Gateway | TypeScript / Node.js | `backend/node-api/package.json` | Node.js 18+ (ES Modules) |
| Frontend Dashboard | TypeScript / React 19 / Vite | `frontend/package.json` | Node.js 18+, React 19.0.0 |
| ML Inference Microservice | Python / FastAPI | `ml-service/requirements.txt` | Python 3.10+, FastAPI 0.115+ |
| Submission Standalone Lab | Pure JavaScript / ES Modules | `submission/website/package.json` | Browser Vanilla JS (zero external dependencies) |

---

## 2. Services, Ports, and Network Topology

| Port | Service Name | Directory | Entry Point | Protocol | Primary Consumers |
|---|---|---|---|---|---|
| `:5173` | Frontend Single Page App | `frontend/` | `npm run dev` (`src/App.tsx`) | HTTP / React SPA | End users, auditors, adjudicators |
| `:3000` | Backend API Gateway (BFF) | `backend/node-api/` | `npm run dev` (`src/server.ts`) | HTTP REST / JSON | React Frontend (`:5173`) |
| `:8000` | ML Inference Microservice | `ml-service/` | `uvicorn app.main:app` | HTTP REST / OpenAPI | Node Gateway (`:3000`), Python scripts |
| `:8001` | Approach 1 Research Hub | `Approch-1/webapp/` | `python webapp/app.py` | HTTP / Jinja2 / REST | Faculty demo, standalone research |
| `:8020` | Approach 3 Agentic Microservice | `Approach-3-Agentic-AI/` | `python run_agentic.py` | HTTP REST / OpenAPI | Node Gateway (`:3000`), benchmark tests |
| `:8080` | Submission Laboratory | `submission/scripts/` | `python serve.py` | HTTP / Static + REST | Offline evaluation, zero-dependency audit |

---

## 3. Data Stores and State

| Data Store | Technology | Path / Location | Ownership | Schemas & Tables |
|---|---|---|---|---|
| Raw Clinical Dataset | Microsoft Excel (`.xlsx`) | `Health Insurance Fraud Claims.xlsx` | Canonical Ground Truth | 4,500 claims, 19 columns, 270 fraud (6.0%) |
| Primary Audit Database | SQLite 3 | `Approch-1/database/claims_decision.db` | Approach 1 & Gateway | `claims_audit`, `user_accounts`, `benchmark_cases` |
| Fallback User Store | JSON / scrypt | `os.tmpdir()/iiitdwd_fraud_node_auth.json` | Node API Gateway | `users`, `evaluations`, `chats` |
| Scikit-learn Checkpoints | Joblib binaries | `Approch-1/models/` | Approach 1 | 6 models: `xgboost.joblib`, `random_forest.joblib`, etc. |
| PyTorch Checkpoints | PyTorch `.pt` tensors | `Approch-2-DL/models/` | Approach 2 | `tabtransformer.pt`, `cnn1d.pt`, `residualmlp.pt`, `mlp.pt`, `autoencoder.pt` |
| Processed Evaluation Logs | JSON & PNG artifacts | `*/evaluation/`, `*/results/` | All Approaches | `agentic_cohort_metrics.json`, `model_results.json`, etc. |

---

## 4. External APIs and Model Providers

| Provider | Purpose | Configuration Key | Fallback Strategy |
|---|---|---|---|
| OpenRouter | Primary LLM Adjudication | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Rotates to `OPENROUTER_FALLBACK_KEY`, then Gemini/Groq |
| Google Gemini | Cloud Secondary LLM | `GEMINI_API_KEY`, `GEMINI_MODEL` | Rotates to Groq, then Fireworks, then local rule engine |
| Groq | Fast LPU Clinical Summary | `GROQ_API_KEY`, `GROQ_MODEL` | Rotates to Fireworks, then local rule engine |
| Fireworks AI | Enterprise Open Weights | `FIREWORKS_API_KEY` | Cascades to embedded clinical heuristics |
| Local Heuristic Rulebook | Zero-Cost Deterministic Fallback | Embedded in `Approch-1` & `Approach-3` | 100% offline, guaranteed response in < 1 ms |

---

## 5. Security and Privacy Boundaries

- **Authentication:** Dual-layer auth. Primary session cookie `hf_session` validated against SQLite; fallback scrypt password verification in Node API gateway.
- **Leakage Controls:** `ClaimStatus` is strictly excluded from all model feature preprocessors (prevents post-adjudication data leakage).
- **Identifier Exclusion:** `ClaimID`, `PatientID`, and `ProviderID` are excluded from feature vectors to prevent memorization.
- **CORS Restriction:** Express gateway and FastAPI microservices restrict CORS strictly to `http://127.0.0.1:5173`, `http://localhost:5173`, and `:3000`.

**Evidence:**
- `Approch-1/webapp/app.py`
- `backend/node-api/src/server.ts`
- `backend/node-api/src/routes/auth.ts`
- `ml-service/app/main.py`
- `ml-service/app/schemas/claims.py`
- `Approach-3-Agentic-AI/run_agentic.py`
- `Approach-3-Agentic-AI/app/main.py`
- `submission/START_DEMO.ps1`
