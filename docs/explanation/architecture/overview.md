---
title: "Architecture Explanation: arc42 and C4 System Blueprint"
description: "Architectural philosophy, C4 Context and Container diagrams, design constraints, and trade-offs of the fraud platform."
quadrant: explanation
audience: [architect, developer, auditor]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["documentation/guides/01_SYSTEM_ARCHITECTURE.md", "backend/node-api/src/server.ts", "ml-service/app/main.py"]
---

# Architecture Explanation: arc42 and C4 System Blueprint

This document details the architectural principles, container boundaries, component models, and design trade-offs governing the **Health Insurance Fraud Intelligence Platform**.

---

## 1. Architectural Philosophy and System Context (C4 Level 1)

Healthcare claims processing operates in a high-stakes regulatory environment (CMS audit compliance, HIPAA privacy rules, and GDPR Article 22 human-in-the-loop mandates). Single-model monoliths fail because:
1. Pure black-box neural networks lack deterministic explainability in court or regulatory audits.
2. Rule-based systems miss non-linear feature interactions and evolving fraud syndicates.
3. Cloud-only LLMs introduce latency bottlenecks, rate limits, and data exfiltration risks.

The platform addresses these challenges through a **decoupled, four-paradigm microservice mesh**:

```
+----------------------------------------------------------------------------------------------------+
|                                    SYSTEM CONTEXT (C4 LEVEL 1)                                     |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|    +----------------------------------+                   +----------------------------------+     |
|    |     Claims Adjuster / SIU        |                   |      Academic / Viva Evaluator   |     |
|    |      (Forensic Operator)         |                   |      (Auditor & Examiner)        |     |
|    +-----------------+----------------+                   +-----------------+----------------+     |
|                      |                                                      |                      |
|                      | HTTPS / WSS (:5173)                                  | HTTP (:8080, :8001)  |
|                      v                                                      v                      |
|    +-----------------------------------------------------------------------------------------+     |
|    |                                                                                         |     |
|    |                 HEALTH INSURANCE FRAUD INTELLIGENCE PLATFORM (LOCAL MESH)               |     |
|    |                                                                                         |     |
|    |  * Multi-Paradigm Scoring: XGBoost (0.9877 F1) + TabTransformer (0.9091 F1)            |     |
|    |  * Agent K Forensic Consensus (7-Tool Dynamic Graph)                                    |     |
|    |  * Deterministic Clinical Rulebook (6-Agent Chain with Exact Additive XAI)             |     |
|    |  * Dual-Mode Cloud LLM Adjudication (OpenRouter/Gemini) + Deterministic Heuristics      |     |
|    |                                                                                         |     |
|    +--------------------+-----------------------------------------------+--------------------+     |
|                         |                                               |                          |
|                         | Outbound HTTPS (Deidentified Only)            | Local File I/O           |
|                         v                                               v                          |
|           +---------------------------+                   +----------------------------+           |
|           |   External Cloud LLMs     |                   |   Local Datastores         |           |
|           |  * OpenRouter (Free Pool) |                   |  * SQLite (claims_audit)   |           |
|           |  * Google Gemini 3.5      |                   |  * Scrypt Auth Store       |           |
|           |  * Groq LPU / Fireworks   |                   |  * Joblib / PyTorch Binaries|          |
|           +---------------------------+                   +----------------------------+           |
+----------------------------------------------------------------------------------------------------+
```

---

## 2. Platform Architecture Mindmap

```mermaid
mindmap
  root((Fraud Platform))
    ::icon(fa fa-shield-halved)
    Presentation Layer
      React 19 Single Page App
        9 Specialized Views
        Real-time Execution Logs
        Waterfall XAI Visualizer
        Zero Console Errors
      Vite 6 Bundler
        Fast HMR
        TypeScript Strict Mode
    BFF Gateway Layer
      Node.js Express :3000
        CORS Restriction 127.0.0.1
        Scrypt Dual-Store Auth
        Proxy to ML & Agentic Nodes
        UUID Tracing Headers
    ML Inference Microservice :8000
      FastAPI Microservice
      Classical Tabular Models
        XGBoost Champion 0.9877 F1
        Random Forest 300 Trees
        HistGradientBoosting
        SVM & DenseMLP
      PyTorch Deep Learning
        TabTransformer Self-Attention
        CNN1D Tabular Sequence
        ResidualMLP Skip Blocks
        Autoencoder Anomaly Detector
    Agentic Forensics :8020
      Approach 3 Chain
        6-Agent Deterministic Pipeline
        7 Clinical Policy Rules
        Exact Additive Attribution
      Agent K Engine :8001
        7-Tool Deliberative Graph
        5-NN Historical Peer Search
        Counterfactual Perturbations
    Persistence & Storage
      SQLite Database
        claims_audit Table
        user_accounts Table
      Checkpoints
        Joblib Binaries
        PyTorch .pt Tensors
```

---

## 3. Container Breakdown (C4 Level 2)

```
+----------------------------------------------------------------------------------------------------+
|                                    CONTAINER DIAGRAM (C4 LEVEL 2)                                  |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ Browser Client ]                                                                                |
|         │                                                                                          |
|         │ HTTP (:5173)                                                                             |
|         ▼                                                                                          |
|  +─────────────────────────────────────────────────────────+                                       |
|  | Presentation Container: React 19 SPA (frontend/)        |                                       |
|  | Components: Overview, ML, DL, Agentic, Decision, Viva   |                                       |
|  +────────────────────────────┬────────────────────────────+                                       |
|                               │ REST / JSON (hf_session Cookie)                                    |
|                               ▼                                                                    |
|  +─────────────────────────────────────────────────────────+        +───────────────────────────+  |
|  | BFF Gateway Container: Node.js Express (:3000)          |───────>| Fallback Scrypt Store     |  |
|  | Routes: /api/auth, /api/ml, /api/dl, /agentic, /chat    |        | (os.tmpdir/node_auth.json)|  |
|  +──────┬─────────────────────┬─────────────────────┬──────+        +───────────────────────────+  |
|         │                     │                     │                                              |
|         │ Forward :8000       │ Forward :8020       │ Auth Proxy :8001                             |
|         ▼                     ▼                     ▼                                              |
|  +───────────────────+ +───────────────────+ +──────────────────────────────────+                  |
|  | FastAPI ML Service| | FastAPI Agentic   | | FastAPI Approach 1 Hub (:8001)   |                  |
|  | (:8000)           | | (:8020)           | | - SQLite claims_decision.db      |                  |
|  | - 6 Classical ML  | | - 6-Agent Chain   | | - Agent K (7-Tool Consensus)     |                  |
|  | - 5 PyTorch NNs   | | - Exact Additive  | | - Multi-Provider LLM Adjudicator |                  |
|  | - 29-Feature Core | |   XAI Engine      | | - Heuristic Circuit-Breaker      |                  |
|  +───────────────────+ +───────────────────+ +─────────────────┬────────────────+                  |
|                                                                │                                   |
|                                                                │ Deidentified Prompts              |
|                                                                ▼                                   |
|                                                       +──────────────────+                         |
|                                                       | Cloud LLM Pool   |                         |
|                                                       | OpenRouter Free  |                         |
|                                                       | Google Gemini    |                         |
|                                                       | Groq / Fireworks |                         |
|                                                       +──────────────────+                         |
+----------------------------------------------------------------------------------------------------+
```

---

## 4. arc42 Building Block Specifications & Code Implementation

### 4.1 Gateway Container: Node.js Express BFF (`backend/node-api/src/server.ts`)

The gateway serves as the single security perimeter, terminating CORS, verifying sessions, and injecting correlation tokens:

```typescript
// backend/node-api/src/server.ts (Implementation Snippet)
import express from 'express'
import cors from 'cors'
import { randomUUID } from 'node:crypto'
import { logger } from './shared/logger.js'

const app = express()
const port = Number(process.env.PORT ?? 3000)

// Trace correlation middleware
app.use((request, response, next) => {
  const requestId = request.header('x-request-id') || randomUUID()
  const startedAt = performance.now()
  response.setHeader('x-request-id', requestId)
  response.on('finish', () => {
    logger.info('http.request.completed', {
      request_id: requestId,
      method: request.method,
      path: request.path,
      status: response.statusCode,
      duration_ms: Math.round(performance.now() - startedAt),
    })
  })
  next()
})

// Strict Origin Lockdown
const allowedOrigins = new Set([
  'http://127.0.0.1:5173',
  'http://localhost:5173',
  'http://127.0.0.1:4173',
  'http://localhost:4173'
])
app.use(cors({
  origin: (origin, done) => done(null, !origin || allowedOrigins.has(origin)),
  credentials: true
}))
```

### 4.2 ML Microservice: Pydantic Leakage Firewall (`ml-service/app/schemas/claims.py`)

To eliminate post-adjudication data leakage, Pydantic V2 models enforce `extra="forbid"` and explicit attribute whitelisting:

```python
# ml-service/app/schemas/claims.py (Implementation Snippet)
from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class ClaimInput(BaseModel):
    """Raw claim payload enforcing strict isolation of post-adjudication status."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    # 11 Required Numerical & Categorical Intake Features
    ClaimAmount: float = Field(ge=0, description="Claim amount in USD")
    ClaimDate: date
    PatientAge: int = Field(ge=0, le=120)
    PatientGender: Literal["F", "M"]
    ProviderSpecialty: Literal["Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"]
    PatientIncome: float = Field(ge=0)
    PatientMaritalStatus: Literal["Divorced", "Married", "Single", "Widowed"]
    PatientEmploymentStatus: Literal["Employed", "Retired", "Student", "Unemployed"]
    ClaimType: Literal["Emergency", "Inpatient", "Outpatient", "Routine"]
    ClaimSubmissionMethod: Literal["Online", "Paper", "Phone"]
    Cluster: int = Field(ge=0, le=3)

    # Descriptive Metadata (Explicitly dropped prior to tensor conversion)
    ClaimID: str | None = Field(default=None)
    PatientID: str | None = Field(default=None)
    ProviderID: str | None = Field(default=None)
    ClaimStatus: Literal["Approved", "Denied", "Pending"] | None = Field(
        default=None,
        description="Post-adjudication target; strictly blocked from model feature vectors."
    )
```

### 4.3 Deep Learning TabTransformer Attention Engine (`Approch-2-DL/scripts/dl_advanced_models.py`)

Tabular features are embedded into vector subspaces and passed through multi-head self-attention:

```python
# Approch-2-DL/scripts/dl_advanced_models.py (Implementation Snippet)
import torch
from torch import nn

class TabTransformer(nn.Module):
    """Linear feature projection + multi-head self-attention + MLP head."""
    def __init__(self, input_dim: int = 29, embed_dim: int = 32, num_heads: int = 4, num_layers: int = 2):
        super().__init__()
        self.feature_embed = nn.Linear(1, embed_dim)
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=embed_dim * 4,
            dropout=0.10,
            batch_first=True,
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(input_dim * embed_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.10),
            nn.Linear(64, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, 29) -> (batch, 29, 1) -> (batch, 29, 32)
        embedded = self.feature_embed(x.unsqueeze(-1))
        attended = self.transformer(embedded)
        return self.head(attended).squeeze(-1)
```

---

## 5. Comprehensive Quality Tree & Cross-Cutting Concepts

| Quality Attribute | Architectural Scenario | Technical Mechanism |
|---|---|---|
| **Zero Target Leakage** | A client submits a payload containing `ClaimStatus: "Denied"`. | Pydantic schema validator drops field; preprocessor asserts 29-feature column whitelist. |
| **Zero Console Errors** | React 19 SPA renders 9 distinct feature tabs on Vite 6. | TypeScript interfaces strictly typed against Gateway schemas; Playwright test suite passes. |
| **High Availability** | OpenRouter free-tier LLM returns HTTP 429 quota exhaustion. | `ClaimDecisionModel` trips 180s cooldown and cascades to Groq $\to$ Gemini $\to$ Local Heuristics ($< 1\text{ ms}$). |
| **Low Latency** | High-throughput claims batch evaluated on standard dual-core CPU. | XGBoost evaluates in $1.2\text{ ms}$; PyTorch models run bounded with `torch.set_num_threads(2)`. |
| **Explainability** | Claims auditor requires exact mathematical justification for denial. | Approach 3 exact additive attribution decomposes score into discrete rule additions. |

**Evidence:** `documentation/guides/01_SYSTEM_ARCHITECTURE.md`, `backend/node-api/src/server.ts`, `ml-service/app/main.py`, `Approch-2-DL/scripts/dl_advanced_models.py`
