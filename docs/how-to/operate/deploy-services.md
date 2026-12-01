---
title: "How to Deploy and Supervise Platform Microservices"
description: Complete operator guide for launching, configuring, and monitoring the full-stack microservice topology across production environments.
quadrant: how-to
audience: [operator, maintainer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["submission/START_DEMO.ps1", "backend/node-api/src/server.ts", "documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md"]
---

# How to Deploy and Supervise Platform Microservices

Use this guide when configuring and supervising the multi-tier microservice architecture in local, test, or production environments.

---

## 1. Port Allocation Matrix

Verify that all required network ports are available on `127.0.0.1`:

| Port | Service Component | Technology | Entry Point |
|---|---|---|---|
| `:5173` | Frontend Single Page App | React 19 + Vite | `npm run dev` |
| `:3000` | Enterprise API Gateway | Node.js + Express | `npm run dev` |
| `:8000` | ML Inference Microservice | Python + FastAPI | `uvicorn app.main:app` |
| `:8001` | Approach 1 Research Hub | Python + FastAPI | `python webapp/app.py` |
| `:8020` | Agentic AI Microservice | Python + FastAPI | `python run_agentic.py` |
| `:8080` | Submission Laboratory | Python + Static | `python serve.py` |

---

## 2. Multi-Terminal Production Launch

To run the complete suite with isolated process logs, execute each command in a dedicated terminal window:

### Terminal 1: Python ML Microservice (Port 8000)
```powershell
cd c:\Users\RAVIPRAKASH\mini-project
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000
```
- **Healthy Log:** `Uvicorn running on http://127.0.0.1:8000`

### Terminal 2: Agentic AI Service (Port 8020)
```powershell
cd c:\Users\RAVIPRAKASH\mini-project
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020
```
- **Healthy Log:** `Uvicorn running on http://127.0.0.1:8020`

### Terminal 3: Node API Gateway (Port 3000)
```powershell
cd c:\Users\RAVIPRAKASH\mini-project\backend\node-api
npm run dev
```
- **Healthy Log:** `Node API listening on http://localhost:3000`

### Terminal 4: React 19 Frontend (Port 5173)
```powershell
cd c:\Users\RAVIPRAKASH\mini-project\frontend
npm run dev
```
- **Healthy Log:** `VITE v6.x ready in ... ms` on `http://127.0.0.1:5173`

---

## 3. Production Health Probes

Automate health checks using loopback probes:

```powershell
$services = @(
  @{ Name="Node Gateway"; Url="http://127.0.0.1:3000/api/health" },
  @{ Name="ML Service"; Url="http://127.0.0.1:8000/health" },
  @{ Name="Agentic Service"; Url="http://127.0.0.1:8020/health" }
)

foreach ($s in $services) {
  try {
    $res = Invoke-RestMethod -Uri $s.Url -Method Get -TimeoutSec 3
    Write-Host "$($s.Name): ONLINE" -ForegroundColor Green
  } catch {
    Write-Host "$($s.Name): OFFLINE ($($_.Exception.Message))" -ForegroundColor Red
  }
}
```

---

## Related
- Runbook: [Service Down Runbook](../../runbooks/service-down.md)
- Reference: [Configuration Reference](../../reference/configuration.md)

**Evidence:** `submission/START_DEMO.ps1`, `documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`
