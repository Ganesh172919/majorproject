---
title: "Threat Model: Full-Stack STRIDE Security Analysis"
description: STRIDE threat modeling, trust boundaries, asset classification, and security control mapping for the platform.
quadrant: record
audience: [security, developer, architect]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "ml-service/app/main.py", "Approch-1/webapp/app.py"]
---

# Threat Model: Full-Stack STRIDE Security Analysis

---

## 1. Scope and System Context

This threat model evaluates the full-stack Health Insurance Fraud Intelligence Platform, including presentation (`:5173`), API gateway (`:3000`), inference services (`:8000`, `:8001`, `:8020`), and datastores.

---

## 2. Asset Classification

| Asset | Classification | Storage Location | Impact of Compromise |
|---|---|---|---|
| Empirical Clinical Dataset | Internal / Confidential | `Health Insurance Fraud Claims.xlsx` | Privacy violation of synthetic patient cohorts |
| Adjudication Audit Trail | Restricted / Auditable | `Approch-1/database/claims_decision.db` | Fraudulent record tampering or verdict repudiation |
| User Session Credentials | Confidential | SQLite `user_accounts` & scrypt store | Unauthorized access to investigator dashboards |
| Cloud LLM API Keys | Restricted | `.env` / Environment variables | Financial exhaustion of API quotas |
| Model Weight Checkpoints | Internal | `*/models/*.joblib`, `*.pt` | Model poisoning or intellectual property theft |

---

## 3. Data Flow Diagram and Trust Boundaries

```mermaid
flowchart LR
    User([Claims Adjuster / Auditor]) -->|HTTPS / Port 5173| Web[React 19 SPA]
    
    subgraph Trust_Boundary_1[Trust Boundary: Local Gateway Mesh]
        Web -->|CORS Filtered / Port 3000| Gateway[Node Express BFF Gateway]
        Gateway -->|Loopback / Port 8000| ML[FastAPI ML Service]
        Gateway -->|Loopback / Port 8020| Agentic[FastAPI Agentic Service]
        Gateway -->|Cookie Proxy / Port 8001| Hub[Approach 1 Hub]
    end

    subgraph Trust_Boundary_2[Trust Boundary: Datastores]
        Hub --> DB[(SQLite: claims_decision.db)]
        Gateway --> Fallback[(scrypt JSON Store)]
    end

    subgraph Trust_Boundary_3[External Network]
        Hub -->|TLS API Calls| CloudLLM{{OpenRouter / Gemini / Groq}}
    end
```

---

## 4. STRIDE Threat Assessment

| ID | Element | Category | Threat Description | Existing Control | Likelihood | Impact | Residual Risk | Owner |
|---|---|---|---|---|---|---|---|---|
| T-01 | Web Gateway | **Spoofing** | Attacker impersonates claims investigator by forging session cookie | Scrypt password hashing with unique salts; HTTP-only signed cookies | Low | High | Low | @jagadeshwar |
| T-02 | Database | **Tampering** | Malicious actor modifies historical fraud verdicts in SQLite | File-level read/write permissions; append-only audit design | Low | Critical | Low | @ganesh |
| T-03 | Audit Trail | **Repudiation** | Adjuster claims they did not approve a fraudulent payout | Audit agent logs timestamped investigator user IDs and IP addresses | Low | Medium | Low | @ganesh |
| T-04 | API Endpoints | **Information Disclosure** | Pydantic validation error echoes sensitive clinical numbers | Custom `RequestValidationError` handlers return only field locations and error types | Low | High | Low | @jagadeshwar |
| T-05 | Gateway / ML | **Denial of Service** | Flooding ML inference endpoint with complex matrix calculations | Node gateway enforces 1 MB body limit, 20s timeout, and single-origin CORS | Medium | Medium | Low | @jagadeshwar |
| T-06 | User Store | **Elevation of Privilege** | Standard viewer gains administrative SIU review permissions | Role-based access control (`role` attribute enforced on critical routes) | Low | High | Low | @ganesh |

**Evidence:** `backend/node-api/src/server.ts`, `ml-service/app/main.py`, `Approch-1/src/database.py`
