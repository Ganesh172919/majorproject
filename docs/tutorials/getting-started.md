---
title: "Tutorial: Getting Started with Health Insurance Fraud Intelligence Platform"
description: "Set up, build, and run the complete multi-tier fraud intelligence platform locally in 15 minutes or less."
quadrant: tutorial
audience: [developer, contributor, operator, evaluator]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-12
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["submission/START_DEMO.ps1", "Approch-1/scripts/browser_verify_complete_suite.py", "backend/node-api/package.json", "frontend/vite.config.ts", "ml-service/app/api/health.py", "Approach-3-Agentic-AI/app/main.py"]
---

# Getting Started with the Health Insurance Fraud Intelligence Platform

In this tutorial, you will set up and launch the entire multi-tier health insurance fraud detection platform on your local workstation and verify its operation using automated health check probes.

For the single-process research portal and an account-only demo, see [Run the local research portal demo](run-local-portal-demo.md).

**Estimated Completion Time:** 10 to 15 minutes.

---

## 1. Quickstart Architecture (ASCII Process View)

```
===================================================================================================================
                                LOCAL FULL-STACK PROCESS MESH (PORT TOPOLOGY)
===================================================================================================================

  [ Browser: Chrome / Edge ]
             │
             │ http://127.0.0.1:5173
             ▼
  +──────────────────────────────────────────────+
  | Terminal 1: React 19 Frontend Dashboard      |  Status: ACTIVE (Port :5173)
  | Process: vite (TypeScript strict mode)       |  Views: 9 Tabs (Overview, ML, DL, Agentic...)
  +──────────────────────┬───────────────────────+
                         │ REST / JSON (hf_session cookie)
                         ▼
  +──────────────────────────────────────────────+
  | Terminal 2: Node.js Express BFF Gateway      |  Status: ACTIVE (Port :3000)
  | Process: tsx watch (src/server.ts)           |  Features: CORS termination, Scrypt auth
  +──────┬───────────────────────┬───────────────+
         │                       │
         │ Proxy (:8000)         │ Proxy (:8020)
         ▼                       ▼
  +──────────────────────+ +─────────────────────+ +──────────────────────────────────+
  | Terminal 3: ML Micro | | Terminal 4: Agentic | | Terminal 5: Approach 1 Hub       |
  | Service (:8000)      | | Service (:8020)     | | (:8001)                          |
  | Process: uvicorn     | | Process: uvicorn    | | Process: run_webapp.py          |
  | ML: XGBoost (0.98 F1)| | Forensics: 6-Agents | | DB: SQLite claims_decision.db   |
  | DL: TabTransformer  | | XAI: Exact Additive | | LLM: OpenRouter Free / Heuristic |
  +──────────────────────+ +─────────────────────+ +──────────────────────────────────+
===================================================================================================================
```

---

## 2. Developer Onboarding Mindmap

```mermaid
mindmap
  root((Getting Started))
    ::icon(fa fa-play)
    Prerequisites Check
      Python 3.10+ (Tested 3.15.0)
      Node.js 18+ (Tested v24.16.0)
      Google Chrome (For Playwright tests)
    Dependency Setup
      Node Gateway: npm install in backend/node-api
      React Frontend: npm install in frontend
      Python Compute: pip install -r requirements.txt
    Service Launch
      PowerShell launcher starts the research portal
      Start the four companion services separately
      Open the React dashboard on port 5173
    Health Verification
      Gateway: GET /api/health (:3000)
      ML Service: GET /health (:8000)
      Agentic AI: GET /health (:8020)
      Playwright 9-Tab Test Suite
```

---

## 3. Step-by-Step Instructions

### Step 1: Clone and Inspect the Repository

Open PowerShell or terminal in your development workspace:

```powershell
cd c:\Users\RAVIPRAKASH\mini-project
```

Verify that the project workbook is present:

```powershell
Test-Path "Health Insurance Fraud Claims.xlsx"
```
**Expected Output:** `True`.

---

### Step 2: Install Node.js Dependencies

Install required packages for the frontend and API gateway:

```powershell
# 1. Install Node API Gateway dependencies
npm --prefix backend/node-api install

# 2. Install React 19 Frontend dependencies
npm --prefix frontend install
```
Both commands should complete successfully before you start the services.

---

### Step 3: Install Python Requirements

Install the dependencies for the machine learning and agentic microservices:

```powershell
python -m pip install -r Approch-1/requirements.txt
python -m pip install -r ml-service/requirements.txt
python -m pip install -r Approach-3-Agentic-AI/requirements.txt
```
**Expected Output:** Packages (`fastapi`, `uvicorn`, `torch`, `scikit-learn`, `xgboost`, `pydantic`) successfully installed.

---

### Step 4: Start the portal and companion services

From the project root, start the research portal on port `8001`:

```powershell
.\submission\START_DEMO.ps1
```

Keep that terminal open. Start each companion service in a separate PowerShell window at the project root:

```powershell
# ML inference service, port 8000
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000
```

```powershell
# Agentic AI service, port 8020
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020
```

```powershell
# Node API gateway, port 3000
npm --prefix backend/node-api run dev
```

```powershell
# React dashboard, port 5173
npm --prefix frontend run dev
```

---

### Step 5: Verify service health in PowerShell

In a new PowerShell window, check the health endpoints. Compare the `status` value in each response.

```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/health
Invoke-RestMethod http://127.0.0.1:3000/api/health
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8020/health
```

| Service | Expected status |
| --- | --- |
| Research portal | `online` |
| Node API gateway | `ok` |
| ML inference service | `ok` |
| Agentic AI service | `healthy` |

---

### Step 6: Interactive Verification in the Browser

1. Open your web browser and navigate to [http://127.0.0.1:5173](http://127.0.0.1:5173).
2. Open **Auth / History** and sign in with your reviewer account.
3. Open **Classical ML** and select the **High-Value Inpatient Surgery** preset.
4. Select **XGBoost** and click **Run XGBoost Prediction**. Inspect the score, verdict, and feature attribution in the result.

---

## 4. Troubleshooting & Common Friction Points

| Symptom | Probable Cause | Exact Solution |
|---|---|---|
| `EADDRINUSE: address already in use :::3000` | A leftover Node process is holding Port 3000. | Run `Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess \| Stop-Process -Force`. |
| `ModuleNotFoundError: No module named 'torch'` | PyTorch was not installed in active environment. | Run `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`. |
| `422 Unprocessable Entity` on prediction | Input claim payload contains forbidden `ClaimStatus`. | Ensure request omits `ClaimStatus` (enforces strict leakage prevention). |
| Browser shows CORS error | Calling Python microservices directly from browser. | Route all API calls through the Express Gateway at `http://127.0.0.1:3000`. |

---

## What You Built

You successfully initialized the full multi-tier microservice architecture:
- Configured and connected a React 19 frontend to a Node.js Express BFF API Gateway.
- Initialized Python FastAPI microservices executing Scikit-learn and PyTorch inference pipelines.
- Verified live end-to-end adjudication with zero console errors.

## Next Steps
- Walk through [First Fraud Investigation Tutorial](first-fraud-investigation.md) to inspect a full claim evaluation.
- Review [Architecture Overview](../explanation/architecture/overview.md) to understand the system design.
- Learn how to run automated tests with [How to Run Tests](../how-to/develop/run-tests.md).

**Evidence**

- Service launch commands and ports. [Portal launcher](../../submission/START_DEMO.ps1), [gateway scripts](../../backend/node-api/package.json), [Vite configuration](../../frontend/vite.config.ts)
- Health response fields. [Research portal](../../Approch-1/webapp/app.py), [gateway](../../backend/node-api/src/routes/health.ts), [ML inference service](../../ml-service/app/api/health.py), [Agentic AI service](../../Approach-3-Agentic-AI/app/main.py)
- Dashboard navigation and prediction controls. [React app](../../frontend/src/App.tsx), [Classical ML page](../../frontend/src/pages/ClassicalMLPage.tsx)
