---
title: "Runbook: Microservice Unreachable / Down"
description: Triage, mitigation, and recovery procedures when an upstream microservice is unreachable or crashing.
quadrant: runbook
audience: [operator]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
last_drill: 2026-11-11
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md"]
---

# Runbook: Microservice Unreachable / Down

**Severity:** SEV1 | **Alert Source:** Node Gateway HTTP 502/504 Bad Gateway

---

## 1. Summary and Impact
The Node API Gateway (`:3000`) cannot reach the upstream Python ML service (`:8000`) or Agentic service (`:8020`). Users see error banners on the frontend, and model predictions fail.

---

## 2. Detection and Symptoms
- Frontend displays: *"Deep learning service unavailable"* or *"Network Error"*.
- Gateway terminal logs: `DL proxy error: fetch failed` or `ECONNREFUSED 127.0.0.1:8000`.

---

## 3. Triage (Under 3 Minutes)

Check which port is offline:

```powershell
# Probe ML Service
curl http://127.0.0.1:8000/health

# Probe Agentic Service
curl http://127.0.0.1:8020/health

# Probe Approach 1 Hub
curl http://127.0.0.1:8001/api/health
```

Determine the failing service from the connection error.

---

## 4. Mitigation (Restart Service)

### If Port 8000 (ML Service) is Down:
```powershell
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000
```
**Verify:** `curl http://127.0.0.1:8000/health` returns `{"status":"healthy"}`.

### If Port 8020 (Agentic Service) is Down:
```powershell
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020
```
**Verify:** `curl http://127.0.0.1:8020/health` returns HTTP 200.

### If Port 8001 (Approach 1 Hub) is Down:
```powershell
python Approch-1/scripts/run_webapp.py
```
**Verify:** `curl http://127.0.0.1:8001/api/health` returns HTTP 200.

---

## 5. Escalation

If a service fails to bind due to port collision (`Address already in use`):
1. Identify the blocking process:
   ```powershell
   Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess
   ```
2. Terminate the orphan process and relaunch.

**Evidence:** `backend/node-api/src/routes/ml.ts`, `documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`
