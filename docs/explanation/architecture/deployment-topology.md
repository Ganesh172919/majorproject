---
title: "Architecture Explanation: Network Topology & Process Isolation"
description: Complete analysis of network port allocation, process isolation boundaries, loopback binding, and failover design.
quadrant: explanation
audience: [architect, operator, security]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["documentation/guides/01_SYSTEM_ARCHITECTURE.md", "submission/START_DEMO.ps1"]
---

# Architecture Explanation: Network Topology & Process Isolation

This document outlines the host-level networking, port assignments, and process isolation boundaries that prevent cross-contamination across approaches.

---

## 1. Local Process Network Topology

All inter-process communication occurs strictly over loopback interfaces (`127.0.0.1` / `localhost`). External clients only access the frontend presentation layer or the public API gateway:

```
+-------------------------------------------------------------------------+
| WORKSTATION / LOCAL HOST ENVIRONMENT                                   |
|                                                                         |
|  [Browser Client]                                                      |
|         │                                                               |
|         ▼ HTTP (Port 5173)                                              |
|  ┌───────────────────────────────┐                                      |
|  │ Frontend: React 19 Vite SPA   │                                      |
|  └──────────────┬────────────────┘                                      |
|                 │ HTTP REST / JSON (Port 3000)                          |
|                 ▼                                                       |
|  ┌───────────────────────────────┐                                      |
|  │ API Gateway: Node.js Express  │                                      |
|  └──────┬───────────────┬────────┘                                      |
|         │               │                                               |
|         │ Port 8000     │ Port 8020                      Port 8001      |
|         ▼               ▼                                ▲              |
|  ┌─────────────┐ ┌──────────────┐                        │ Session/Auth |
|  │ ML Service  │ │ Agentic AI   │                        │              |
|  │ (FastAPI)   │ │ (FastAPI)    │                ┌───────┴──────────┐   |
|  └─────────────┘ └──────────────┘                │ Approach 1 Hub   │   |
|                                                  │ (FastAPI/Jinja)  │   |
|                                                  └────────┬─────────┘   |
|                                                           ▼             |
|                                                  ┌──────────────────┐   |
|                                                  │ SQLite Database  │   |
|                                                  └──────────────────┘   |
+-------------------------------------------------------------------------+
```

---

## 2. Process Isolation Rationale

1. **Independent Python Environments:** Approach 1 and Approach 2 share core tabular dependencies but maintain isolated script directories (`Approch-1/src` vs `Approch-2-DL/scripts`).
2. **Crash Containment:** A crash in the PyTorch neural network runtime or an uncaught CUDA exception in `:8000` does not crash the Node.js API Gateway or the Approach 1 SQLite Hub.
3. **Selective Horizontal Scaling:** Compute-heavy inference microservices can be scaled independently of the gateway and presentation layers.

**Evidence:** `documentation/guides/01_SYSTEM_ARCHITECTURE.md`, `submission/START_DEMO.ps1`
