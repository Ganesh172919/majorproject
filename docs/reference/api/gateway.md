---
title: "API Reference: Node.js Express Gateway"
description: "Complete route, parameter, authentication, and proxy schema specification for the Enterprise Backend-for-Frontend Gateway (:3000)."
quadrant: reference
audience: [api-consumer, backend-engineer, architect, developer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "backend/node-api/src/routes/auth.ts", "backend/node-api/src/routes/ml.ts", "backend/node-api/src/routes/chat.ts"]
---

# API Reference: Node.js Express Gateway (Port 3000)

**Base URL:** `http://127.0.0.1:3000`  
**Protocol:** HTTP/1.1 REST / JSON  
**Implementation:** `backend/node-api/src/server.ts`  
**Framework:** Node.js 18+ / Express / TypeScript (ES Modules)  
**CORS Lockdown:** Strictly whitelists `http://127.0.0.1:5173`, `http://localhost:5173`, `http://127.0.0.1:4173`, `http://localhost:4173`. External origins receive HTTP 403.

---

## 1. Gateway Routing Architecture (ASCII View)

```
===================================================================================================================
                                      BFF GATEWAY ROUTING TOPOLOGY (ASCII)
===================================================================================================================

  [ React 19 Frontend SPA (:5173) ]
                 │
                 │ HTTP REST / JSON (Credentials Included)
                 ▼
  +─────────────────────────────────────────────────────────────────────────────────────────────+
  |                               NODE.JS EXPRESS BFF GATEWAY (:3000)                           |
  |                                                                                             |
  |  Middleware Pipeline:                                                                       |
  |  [Trace Correlation (x-request-id)] ──► [CORS Guard] ──► [Body Parser (1MB limit)]          |
  +──────┬───────────────────────┬─────────────────────────┬───────────────────────┬────────────+
         │                       │                         │                       │
         │ /api/health           │ /api/auth/*             │ /api/ml/*             │ /agentic/*
         │                       │ /api/claims/*           │ /api/dl/*             │
         ▼                       ▼                         ▼                       ▼
  +──────────────+        +──────────────+          +──────────────+        +──────────────+
  | Health Check |        | Session Auth |          | Python ML    |        | Approach 3   |
  | Gateway Ping |        | (Proxy :8001 |          | Service      |        | Agentic AI   |
  | Status: OK   |        |  or Fallback |          | (:8000)      |        | (:8020)      |
  |              |        |  Scrypt JSON)|          | 11 Models    |        | 6-Agent Chain|
  +──────────────+        +──────────────+          +──────────────+        +──────────────+
===================================================================================================================
```

---

## 2. Gateway Capabilities Mindmap

```mermaid
mindmap
  root((BFF Gateway))
    ::icon(fa fa-server)
    Security & Perimeters
      Strict CORS Lockdown (127.0.0.1 only)
      x-request-id UUID Ingestion & Propagation
      Payload Size Limiter (1 MB Ceiling)
      Scrypt Password Verification & Timing-Safe Checks
    Upstream Microservice Routing
      Proxy to ML Compute (:8000)
        Classical ML Classifiers
        PyTorch Deep Neural Networks
      Proxy to Agentic Service (:8020)
        6-Agent Sequential Pipeline
        Dual-case payload support
      Proxy to Research Hub (:8001)
        Shared SQLite account session
        LLM Qualitative Adjudication
    Audit & Personal History
      Session Cookie hf_session
      Local JSON Store (os.tmpdir/node_auth.json)
      Cross-paradigm benchmark metrics cache
```

---

## 3. Endpoints Specification

### 3.1 System Health: `GET /api/health`

Verifies that the Node.js Express Gateway is online, configured, and capable of binding to upstream services.

- **Operation ID:** `healthCheck`
- **Auth Required:** None
- **Rate Limit:** Unrestricted

#### Request
```bash
curl --fail "http://127.0.0.1:3000/api/health"
```

#### Response `200 OK`
```json
{
  "status": "ok"
}
```

---

### 3.2 User Authentication: `POST /api/auth/login`

Authenticates credentials using a dual-store architecture: forwards request to the primary SQLite database via Port `:8001`; if `:8001` is offline, falls back to the local `scrypt` encrypted store at `os.tmpdir()/iiitdwd_fraud_node_auth.json`.

- **Operation ID:** `loginUser`
- **Auth Required:** None
- **Headers Set:** `Set-Cookie: hf_session=<signed_token>; Path=/; HttpOnly; SameSite=Lax`

#### Request Body
```json
{
  "username": "ganesh",
  "password": "yourpassword"
}
```

#### Response `200 OK`
```json
{
  "status": "authenticated",
  "user": {
    "id": 1,
    "username": "ganesh",
    "role": "approach_1_lead",
    "full_name": "J. Ganesh"
  }
}
```

---

### 3.3 Deep Learning Inference: `POST /api/dl/predict`

Proxies inference requests to the Python FastAPI ML microservice on Port `:8000`.

- **Operation ID:** `predictDL`
- **Auth Required:** Yes (via `requireAuth` checking `hf_session`)
- **Query Parameter:** `model` (Literal: `TabTransformer`, `CNN1D`, `ResidualMLP`, `MLP`, `Autoencoder`. Default: `TabTransformer`).
- **Timeout Ceiling:** 20,000 ms via `AbortSignal.timeout(20_000)`

#### Request Example
```bash
curl --fail --request POST "http://127.0.0.1:3000/api/dl/predict?model=TabTransformer" \
  --header "Content-Type: application/json" \
  --header "Cookie: hf_session=demo-session-token" \
  --data '{
    "ClaimAmount": 7450.00,
    "ClaimDate": "2024-03-15",
    "PatientAge": 48,
    "PatientGender": "M",
    "ProviderSpecialty": "Cardiology",
    "PatientIncome": 32000.00,
    "PatientMaritalStatus": "Married",
    "PatientEmploymentStatus": "Employed",
    "ClaimType": "Routine",
    "ClaimSubmissionMethod": "Online",
    "Cluster": 1
  }'
```

#### Response `200 OK`
```json
{
  "model_name": "TabTransformer",
  "model_version": "1.0.0",
  "prediction": "Fraud",
  "fraud_score": 0.9091,
  "score_is_calibrated": false,
  "feature_count": 29,
  "feature_contract": "29-feature-leak-free-contract",
  "consumed_input_fields": [
    "ClaimAmount", "ClaimDate", "PatientAge", "PatientGender",
    "ProviderSpecialty", "PatientIncome", "PatientMaritalStatus",
    "PatientEmploymentStatus", "ClaimType", "ClaimSubmissionMethod", "Cluster"
  ],
  "excluded_input_fields": [
    "ClaimID", "PatientID", "ProviderID", "DiagnosisCode",
    "ProcedureCode", "ClaimStatus", "ProviderLocation"
  ],
  "score_kind": "uncalibrated classifier score",
  "reconstruction_error": null
}
```

---

### 3.4 Classical ML Inference: `POST /api/ml/predict`

Proxies request to Python ML service on `:8000` for scikit-learn tabular inference.

- **Query Parameter:** `model` (`XGBoost`, `RandomForest`, `HistGradientBoosting`, `DenseMLP`, `SVM`, `LogisticRegression`). Default: `RandomForest`.

---

### 3.5 Agentic Forensics Proxy: `POST /agentic/predict`

Proxies request to Approach 3 Agentic Microservice on `:8020`. Accepts both `snake_case` and `PascalCase` payloads.

#### Response `200 OK`
```json
{
  "prediction": "Fraud",
  "fraud_score": 0.89,
  "model_name": "Approach3-RuleAgentChain",
  "feature_count": 6,
  "agent_id": "a94f8b1c2e01",
  "audit_trail": [
    { "agent": "ingestion", "status": "completed", "latency_ms": 0.31 },
    { "agent": "validation", "status": "completed", "latency_ms": 0.22 },
    { "agent": "risk-scorer", "status": "completed", "latency_ms": 0.58 },
    { "agent": "xai-explainer", "status": "completed", "latency_ms": 0.44 },
    { "agent": "decision-policy", "status": "completed", "latency_ms": 0.36 },
    { "agent": "audit", "status": "completed", "latency_ms": 0.49 }
  ]
}
```

---

## 4. Implementation Code Snippets (`backend/node-api/src/routes/auth.ts`)

```typescript
// backend/node-api/src/routes/auth.ts (Production Implementation)
import { Router, type Request, type Response, type NextFunction } from "express"
import crypto from "crypto"

export function requireAuth(req: Request, res: Response, next: NextFunction): void {
  // Demo mode bypass: allows evaluators to inspect routes during live viva
  if (process.env.ENABLE_DEMO_LOGIN === "true" || process.env.ENABLE_DEMO_LOGIN === "1") {
    return next()
  }

  const cookieHeader = req.headers.cookie
  const cookies = parseCookies(cookieHeader)
  const sessionId = cookies["hf_session"]

  if (!sessionId) {
    res.status(401).json({ error: "Authentication required", login_url: "/api/auth/login" })
    return
  }

  next()
}

export function verifyPassword(password: string, storedHash: string): boolean {
  const [salt, keyHex] = storedHash.split(":")
  if (!salt || !keyHex) return false
  const derived = crypto.scryptSync(password, salt, 64).toString("hex")
  return crypto.timingSafeEqual(Buffer.from(keyHex, "hex"), Buffer.from(derived, "hex"))
}
```

**Evidence:** `backend/node-api/src/server.ts`, `backend/node-api/src/routes/ml.ts`, `backend/node-api/src/routes/auth.ts`
