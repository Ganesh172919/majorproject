---
title: "Security Explanation: Trust Boundaries and Data Flows"
description: "Narrative of authentication, authorization, CORS enforcement, secrets management, and data isolation across microservice boundaries."
quadrant: explanation
audience: [security, developer, architect, auditor]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "backend/node-api/src/routes/auth.ts", "ml-service/app/schemas/claims.py"]
---

# Security Explanation: Trust Boundaries and Data Flows

This document details the security architecture, network trust boundaries, secrets isolation policies, and data flow protections implemented across the Health Insurance Fraud Intelligence Platform.

---

## 1. Trust Boundaries and System Data Flow

```mermaid
flowchart TD
    User([Claims Adjuster / Examiner Browser])
    
    subgraph Boundary0[Untrusted External Zone: User Client]
        User
    end

    subgraph Boundary1[Trust Boundary: Presentation & BFF Gateway]
        direction TB
        Frontend[React 19 Dashboard\n:5173]
        Gateway[Node.js Express BFF Gateway\n:3000]
        SessionStore[(Local Scrypt Session Store\nos.tmpdir/node_auth.json)]
        Gateway --> SessionStore
    end

    subgraph Boundary2[Trust Boundary: Internal Microservice Network 127.0.0.1]
        direction TB
        MLService[FastAPI ML Service\n:8000]
        AgenticService[FastAPI Agentic Service\n:8020]
        ResearchHub[FastAPI Research Hub\n:8001]
        SQLiteDB[(SQLite Database\nclaims_decision.db)]
        ResearchHub --> SQLiteDB
    end

    subgraph Boundary3[Untrusted External AI Cloud APIs]
        CloudLLM{{OpenRouter / Gemini / Groq / Fireworks}}
    end

    User -->|HTTPS / Port 5173| Frontend
    Frontend -->|CORS Restricted REST / JSON| Gateway
    Gateway -->|Loopback HTTP Proxy| MLService
    Gateway -->|Loopback HTTP Proxy| AgenticService
    Gateway -->|Cookie Forwarding Auth Proxy| ResearchHub
    ResearchHub -->|Deidentified Payload Only| CloudLLM
```

---

## 2. Key Security Mechanisms and Controls

### 2.1 Cross-Origin Resource Sharing (CORS) Restriction
The Express BFF Gateway acts as the sole API termination point for the frontend. In `backend/node-api/src/server.ts`, CORS is strictly locked down:
- Permitted Origins: `http://127.0.0.1:5173`, `http://localhost:5173`, and `:3000`.
- All requests originating from unlisted external domains are rejected with HTTP 403 Forbidden.

### 2.2 Server-Side Secrets Isolation
All cloud credentials (`OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `FIREWORKS_API_KEY`, and `SESSION_SECRET`) reside exclusively in server-side environment variables:
- No API keys are bundled into client-side Vite JavaScript assets (`import.meta.env`).
- Frontend components communicate exclusively with the BFF gateway (`:3000`); the browser never communicates directly with cloud LLM providers.

### 2.3 Session Authentication and Scrypt Password Storage
- User sessions are governed by the `hf_session` cookie (`HttpOnly`, `SameSite=Lax`), preventing cross-site scripting (XSS) extraction.
- Passwords are encrypted using Node.js native `crypto.scryptSync` with a 16-byte random salt and 64-byte key length.
- Password equality is checked via `crypto.timingSafeEqual` to eliminate side-channel timing attacks.

### 2.4 Privacy & Data Deidentification Boundary
When adjudicating claims with external cloud LLMs:
- **Identifiers are Stripped:** `ClaimID`, `PatientID`, and `ProviderID` are deleted from memory before serializing the prompt packet.
- **Post-Adjudication Status Excluded:** `ClaimStatus` and `FraudLabel` are never sent.
- **Reviewer Note Sanitization:** Optional human reviewer input is encapsulated in an untrusted text boundary to neutralize prompt injection exploits (OWASP LLM01).

### 2.5 Target Leakage Architectural Firewall
Target leakage is prevented at compile time and runtime:
- Pydantic V2 input schemas enforce `extra="forbid"`.
- If an upstream client attempts to supply `ClaimStatus`, the Pydantic preprocessor raises an immediate HTTP 422 Unprocessable Entity error before feature matrices are computed.

**Evidence:** `backend/node-api/src/server.ts`, `backend/node-api/src/routes/auth.ts`, `ml-service/app/schemas/claims.py`, `Approch-1/src/decision_model.py`
