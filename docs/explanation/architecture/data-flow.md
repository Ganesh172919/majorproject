---
title: "Architecture Explanation: Data Flow & Request Lifecycles"
description: "Sequence diagrams, ASCII pipeline pipes, and implementation narrative tracing synchronous ML inference, LLM adjudication, and forensic audit logging."
quadrant: explanation
audience: [architect, developer, backend-engineer, auditor]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/routes/ml.ts", "ml-service/app/api/predictions.py", "Approch-1/src/database.py"]
---

# Architecture Explanation: Data Flow & Request Lifecycles

This document traces the lifecycle of a healthcare claim payload across the presentation, gateway, compute, and persistence layers. It details the exact byte flow, protocol headers, schema transformations, and circuit-breaker failover mechanisms.

---

## 1. End-to-End Data Pipeline Architecture (ASCII View)

```
===================================================================================================================
                                      DATA FLOW & INFERENCE LIFECYCLE (ASCII)
===================================================================================================================

 [ 1. REACT 19 SPA CLIENT (:5173) ]
       │
       │ HTTP POST /api/dl/predict?model=TabTransformer
       │ Headers: Content-Type: application/json | Cookie: hf_session=<signed_cookie>
       │ Payload: { ClaimAmount: 7450.00, PatientAge: 48, PatientIncome: 32000.00, ... }
       ▼
 [ 2. NODE.JS EXPRESS BFF GATEWAY (:3000) ]
       │
       ├─► Check Origin: Whitelist { 127.0.0.1:5173, localhost:5173 }
       ├─► Inject Trace Token: Header 'x-request-id: <uuid-v4>'
       ├─► Verify Session: Decodes cookie -> verifies SQLite session or local scrypt fallback
       │
       │ Internal HTTP Proxy (AbortSignal.timeout: 20,000 ms)
       │ HTTP POST http://127.0.0.1:8000/predict/dl?model=TabTransformer
       ▼
 [ 3. FASTAPI ML MICROSERVICE (:8000) ]
       │
       ├─► Schema Validation: Pydantic V2 ClaimInput (extra="forbid", allow_inf_nan=False)
       ├─► Target Leakage Firewall: Strips ClaimStatus, ClaimID, PatientID, ProviderID
       ├─► Feature Transformation:
       │     * Extract Temporal Parts: ClaimYear, ClaimMonth, ClaimDayOfWeek from ClaimDate
       │     * Continuous Scaling: StandardScaler z = (x - mu) / sigma
       │     * Categorical Projection: 22 One-Hot Dummy columns
       │     * Matrix Assembly: 29-Feature Float32 Tensor shape (1, 29)
       │
       │ Tensor Forward Pass
       ▼
 [ 4. PYTORCH MODEL (TabTransformer.pt) ]
       │
       ├─► Per-Feature Linear Projection -> Embedding dim = 32
       ├─► 2-Layer TransformerEncoder (Multi-Head Self-Attention, nhead=4)
       ├─► 2-Layer Dense Head -> Logit -> Sigmoid
       ▼
 [ 5. RETURN PIPELINE ]
       │
       │ PredictionResponse JSON: { prediction: "Fraud", fraud_score: 0.9091, calibrated: false }
       │ ML Service (:8000) ──► Node Gateway (:3000) ──► React 19 Frontend (:5173)
       ▼
 [ 6. PERSISTENCE & AUDIT LOGGING ]
       │
       └─► SQLite 3 (claims_decision.db):
             INSERT INTO claims_audit (claim_id, verdict, fraud_score, created_at)
             VALUES ('CLM-94021', 'FLAGGED_FOR_INVESTIGATION', 0.9091, '2026-11-11T22:15:00Z');
===================================================================================================================
```

---

## 2. Request Typology Mindmap

```mermaid
mindmap
  root((Request Types))
    ::icon(fa fa-network-wired)
    Synchronous ML / DL Inference
      Route: POST /api/ml/predict or /api/dl/predict
      Target: FastAPI Port 8000
      SLA: Under 10 ms (XGBoost 1.2ms, DL 8.5ms)
      Payload: 29-Feature Strict Contract
    Agentic Forensics
      Route: POST /agentic/predict
      Target: FastAPI Port 8020 (Approach 3)
      Engine: 6-Agent Sequential Pipeline
      Output: Score + Exact Additive Rule Impacts
    Deep Investigation Packet
      Route: POST /api/agentic/investigate
      Target: Approach 1 Hub Port 8001 (Agent K)
      Engine: 7-Tool Consensus Graph + 5-NN Search
      Output: Comprehensive SIU Investigation Memo
    Qualitative LLM Triage
      Route: POST /api/decision/custom
      Target: Port 8001 Decision Model
      Primary: OpenRouter Free / Gemini 3.5 Flash-Lite
      Circuit Breaker: Automatic Cooldown + Local Heuristic Fallback
```

---

## 3. Sequence Tracing: Synchronous Deep Learning Inference

```mermaid
sequenceDiagram
    autonumber
    actor Adjuster as Claims Examiner
    participant UI as React 19 SPA (:5173)
    participant Gateway as Node Express Gateway (:3000)
    participant ML as FastAPI ML Service (:8000)
    participant Preprocessor as Scikit-Learn Preprocessor
    participant Model as PyTorch TabTransformer (:8000)

    Adjuster->>UI: Selects "High-Value Inpatient" claim & clicks "Evaluate DL"
    UI->>Gateway: POST /api/dl/predict?model=TabTransformer<br/>Cookie: hf_session | Body: JSON
    Note over Gateway: Checks CORS & Origin<br/>Validates session cookie<br/>Assigns x-request-id: 7a8f-4b12
    Gateway->>ML: POST http://127.0.0.1:8000/predict/dl?model=TabTransformer
    Note over ML: Pydantic ClaimInput validation<br/>Asserts extra="forbid"<br/>Strips ClaimStatus (Leakage Firewall)
    ML->>Preprocessor: Transform raw claim -> 29-feature numerical vector
    Preprocessor-->>ML: Float32 Tensor shape (1, 29)
    ML->>Model: Forward pass through TransformerEncoder
    Model-->>ML: Raw logit 2.3026 -> Sigmoid = 0.9091
    ML-->>Gateway: 200 OK { prediction: "Fraud", fraud_score: 0.9091, latency_ms: 8.5 }
    Gateway-->>UI: 200 OK (Proxied with x-request-id header)
    UI->>Adjuster: Updates gauge to 90.9% and renders high-risk visual banner
```

---

## 4. Sequence Tracing: LLM Triage with Automatic Fallback

```mermaid
sequenceDiagram
    autonumber
    actor Adjuster as Claims Examiner
    participant UI as React 19 SPA (:5173)
    participant Gateway as Node Express Gateway (:3000)
    participant Hub as Approach 1 Hub (:8001)
    participant OpenRouter as OpenRouter Cloud LLM
    participant Heuristics as Local Heuristic Engine (< 1ms)
    participant DB as SQLite (claims_decision.db)

    Adjuster->>UI: Requests Tier-2 Qualitative Adjudication
    UI->>Gateway: POST /api/decision/custom
    Gateway->>Hub: Forward request to ClaimDecisionModel
    Note over Hub: Allowlist 10 deidentified fields<br/>Excludes ClaimID, PatientID, ClaimStatus<br/>Wraps reviewer notes in untrusted delimiter

    alt Cloud Provider Healthy
        Hub->>OpenRouter: POST /api/v1/chat/completions (nemotron-3.5-lightning:free)
        OpenRouter-->>Hub: 200 OK with JSON verdict
        Note over Hub: Strips CoT <think> tokens<br/>Validates against AdjudicationSchema
    else HTTP 429 Quota Exhaustion / Network Timeout
        OpenRouter-->>Hub: 429 Too Many Requests (Retry-After: 180s)
        Note over Hub: Sets _openrouter_cooldown_until = now + 180s<br/>Trips Circuit Breaker to Local Heuristics
        Hub->>Heuristics: Evaluate 6 screening rules & 6 model probabilities
        Heuristics-->>Hub: Computed verdict in 0.4 ms (Zero-Downtime Guarantee)
    end

    Hub->>DB: INSERT INTO claims_audit (verdict, score, rationale, provider)
    Hub-->>Gateway: 200 OK (Structured Adjudication Response)
    Gateway-->>UI: 200 OK (Rendered on React Decision Tab)
    UI->>Adjuster: Displays Clinical Rationale & Recommended SIU Action
```

---

## 5. Concrete Code Snippets on Implementation

### 5.1 Node.js Express Forwarding Controller (`backend/node-api/src/routes/ml.ts`)

```typescript
// backend/node-api/src/routes/ml.ts (Production Implementation)
import { Router, Request, Response } from "express"
import { requireAuth } from "./auth.js"

const router = Router()
const ML_SERVICE_URL = process.env.ML_SERVICE_URL ?? "http://127.0.0.1:8000"

router.post("/dl/predict", requireAuth, async (req: Request, res: Response) => {
  const model = (req.query.model as string) || "TabTransformer"
  try {
    const upstream = await fetch(
      `${ML_SERVICE_URL}/predict/dl?model=${encodeURIComponent(model)}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-request-id": req.header("x-request-id") ?? ""
        },
        body: JSON.stringify(req.body),
        signal: AbortSignal.timeout(20_000), // 20s timeout ceiling
      }
    )
    const data = await upstream.json()
    if (!upstream.ok) {
      res.status(upstream.status).json(data)
      return
    }
    res.json(data)
  } catch (err: any) {
    res.status(502).json({
      error: "Deep learning service unavailable",
      detail: String(err?.message ?? err)
    })
  }
})
```

### 5.2 Python FastAPI Preprocessing & Prediction (`ml-service/app/api/predictions.py`)

```python
# ml-service/app/api/predictions.py (Production Implementation)
from fastapi import APIRouter, HTTPException, Query
import torch
from app.schemas.claims import ClaimInput, PredictionResponse
from app.services.model_registry import registry

router = APIRouter()

@router.post("/predict/dl", response_model=PredictionResponse)
async def predict_deep_learning(
    claim: ClaimInput,
    model: str = Query(default="TabTransformer", description="DL architecture name")
):
    """Executes tabular neural network forward pass on 29-feature tensor."""
    if model not in registry.dl_models:
        raise HTTPException(status_code=404, detail=f"Model '{model}' not found in registry.")

    # 1. Transform Pydantic claim into 29-feature tensor
    tensor_features = registry.transform_claim(claim)  # shape: (1, 29)

    # 2. Synchronous PyTorch inference
    with torch.no_grad():
        net = registry.dl_models[model]
        net.eval()
        raw_logit = net(tensor_features)
        probability = float(torch.sigmoid(raw_logit).item())

    # 3. Decision thresholding (default θ = 0.50)
    verdict = "Fraud" if probability >= 0.50 else "Legitimate"

    return PredictionResponse(
        model_name=model,
        model_version="1.0.0",
        prediction=verdict,
        fraud_score=round(probability, 4),
        score_is_calibrated=False,
        feature_count=29,
        feature_contract="29-feature-leak-free-v1",
        consumed_input_fields=registry.consumed_fields,
        excluded_input_fields=["ClaimStatus", "ClaimID", "PatientID", "ProviderID"]
    )
```

**Evidence:** `backend/node-api/src/routes/ml.ts`, `ml-service/app/api/predictions.py`, `Approch-1/src/database.py`
