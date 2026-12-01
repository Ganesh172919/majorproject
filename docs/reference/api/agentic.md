---
title: "API Reference: Approach 3 Agentic Microservice"
description: "Complete route, dual-case Pydantic schema, and audit trail specification for the standalone 6-agent forensic microservice (:8020)."
quadrant: reference
audience: [api-consumer, ai-engineer, developer, auditor]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/app/main.py", "Approach-3-Agentic-AI/app/api/predict.py", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# API Reference: Approach 3 Agentic Microservice (Port 8020)

**Base URL:** `http://127.0.0.1:8020`  
**Protocol:** HTTP/1.1 REST / JSON (OpenAPI 3.1)  
**Implementation:** `Approach-3-Agentic-AI/app/api/predict.py`  
**Framework:** Python 3.10+ / FastAPI / Uvicorn  
**Pipeline:** Sequential 6-agent forensic chain with exact additive attribution and FIFO audit ring buffer.

---

## 1. Six-Agent Pipeline Execution Architecture (ASCII View)

```
===================================================================================================================
                                6-AGENT SEQUENTIAL FORENSIC CHAIN (ASCII VIEW)
===================================================================================================================

 Incoming Request: POST /agentic/predict/
 Payload (Dual-Case Supported: PascalCase or snake_case)
 │
 ▼
 [ AGENT 1: INGESTION AGENT ]
 ├─► Normalizes aliases: ClaimAmount -> claim_amount, PatientAge -> patient_age, etc.
 ├─► Formats diagnosis and procedure codes into uniform arrays
 └─► Latency: ~0.31 ms | Status: COMPLETED
 │
 ▼
 [ AGENT 2: VALIDATION AGENT ]
 ├─► Enforces non-negative bounds (ge=0, le=120)
 ├─► Audits domain vocabulary: KNOWN_SPECIALTIES, KNOWN_CLAIM_TYPES, KNOWN_METHODS
 └─► Latency: ~0.22 ms | Status: COMPLETED
 │
 ▼
 [ AGENT 3: RISK SCORER AGENT ]
 ├─► Evaluates 7 deterministic clinical heuristics
 ├─► Computes additive risk: score = min(0.05 + 0.28 * N_HIGH + 0.14 * N_MED, 0.96)
 └─► Latency: ~0.58 ms | Status: COMPLETED
 │
 ▼
 [ AGENT 4: XAI EXPLAINER AGENT ]
 ├─► Performs exact additive rule partitioning (Exact sum: delta = score - 0.05)
 ├─► Calculates per-feature attribution impacts
 └─► Latency: ~0.44 ms | Status: COMPLETED
 │
 ▼
 [ AGENT 5: DECISION POLICY AGENT ]
 ├─► Evaluates threshold: score >= 0.50 -> "Fraud", else "Legitimate"
 ├─► Assigns review route: ROUTINE_REVIEW, MANUAL_REVIEW, or ESCALATE_TO_SIU
 └─► Latency: ~0.36 ms | Status: COMPLETED
 │
 ▼
 [ AGENT 6: AUDIT & CUSTODY AGENT ]
 ├─► Generates 12-char SHA-256 custody transaction hash
 ├─► Appends immutable span into in-memory FIFO ring (maxlen=500)
 └─► Latency: ~0.49 ms | Status: COMPLETED
 │
 ▼
 Emitted AgentResponse JSON (Average Total Latency: ~2.4 ms)
===================================================================================================================
```

---

## 2. Agentic Architecture Mindmap

```mermaid
mindmap
  root((Approach 3 Chain))
    ::icon(fa fa-project-diagram)
    Ingestion & Schema Guard
      Dual-Case Aliasing
        Accepts PascalCase from Excel/ML
        Accepts snake_case from React SPA
      Vocabulary Auditing
        5 Provider Specialties
        4 Claim Types
        3 Submission Methods
    Deterministic Rulebook
      Base Risk Floor: 0.05
      Score Ceiling: 0.96
      High Risk (+0.28 Each)
        INCOME_RATIO_EXTREME (>= 20%)
        SPECIALTY_AGE_MISMATCH (Pediatrics on adult)
        ROUTINE_BILLING_SPIKE (Routine >= $6,500)
        HIGH_VALUE_LOW_INCOME
      Medium Risk (+0.14 Each)
        INCOME_RATIO_ELEVATED (12.5% - 20%)
        EMERGENCY_UNDER_BILLING (< $200)
        MANUAL_PAPER_HIGH_VALUE (Paper >= $8,000)
    Forensic Outputs
      Exact Additive XAI
      Triage Routing (Routine / Manual / SIU)
      Bounded Audit Ring (FIFO maxlen=500)
```

---

## 3. Endpoints Specification

### 3.1 Health Check: `GET /health`

Returns operational health and registered agent count.

#### Response `200 OK`
```json
{
  "status": "healthy",
  "service": "agentic-ai-fraud-detection",
  "agents": 6
}
```

---

### 3.2 Forensic Adjudication: `POST /agentic/predict/`

Executes the sequential 6-agent forensic pipeline. Supports both `snake_case` and `PascalCase`.

#### Request Body Example (snake_case)
```json
{
  "claim_amount": 9450.00,
  "patient_age": 52,
  "patient_income": 31000.00,
  "claim_type": "Routine",
  "provider_specialty": "Pediatrics",
  "submission_method": "Paper"
}
```

#### Response `200 OK` (`AgentResponse`)
```json
{
  "prediction": "Fraud",
  "fraud_score": 0.96,
  "model_name": "Approach3-RuleAgentChain",
  "feature_count": 6,
  "agent_id": "f8a1c904e2b7",
  "audit_trail": [
    {
      "agent": "ingestion",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.100Z",
      "latency_ms": 0.31,
      "details": { "fields_used": ["claim_amount", "patient_age", "patient_income", "claim_type", "provider_specialty", "submission_method"] }
    },
    {
      "agent": "validation",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.101Z",
      "latency_ms": 0.22,
      "details": { "warnings": [] }
    },
    {
      "agent": "risk-scorer",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.102Z",
      "latency_ms": 0.58,
      "details": {
        "rules_triggered": [
          { "rule": "INCOME_RATIO_EXTREME", "severity": "HIGH", "detail": "Claim equals 30.5% of annual income (>=20%)." },
          { "rule": "SPECIALTY_AGE_MISMATCH", "severity": "HIGH", "detail": "Pediatrics specialty billed for adult patient (age 52)." },
          { "rule": "ROUTINE_BILLING_SPIKE", "severity": "HIGH", "detail": "Routine claim amount ($9,450.00) exceeds $6,500 threshold." },
          { "rule": "MANUAL_PAPER_HIGH_VALUE", "severity": "MEDIUM", "detail": "Manual Paper submission >=$8,000 lacks automated validation." }
        ]
      }
    },
    {
      "agent": "xai-explainer",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.103Z",
      "latency_ms": 0.44,
      "details": {
        "method": "exact additive rule attribution",
        "base_score": 0.05,
        "score": 0.96
      }
    },
    {
      "agent": "decision-policy",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.104Z",
      "latency_ms": 0.36,
      "details": { "verdict": "Fraud", "threshold": 0.50, "review_route": "ESCALATE_TO_SIU" }
    },
    {
      "agent": "audit",
      "status": "completed",
      "timestamp": "2026-11-11T22:20:00.105Z",
      "latency_ms": 0.49,
      "details": { "requires_human_review": true, "audit_id": "f8a1c904e2b7" }
    }
  ]
}
```

---

## 4. Implementation Code Snippets (`Approach-3-Agentic-AI/app/api/predict.py`)

### Dual-Case Pydantic Aliasing Validator

```python
# Approach-3-Agentic-AI/app/api/predict.py (Production Implementation)
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Any, Dict, List, Optional, Union

class ClaimInput(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    claim_amount: float = Field(..., ge=0, description="Claim amount in USD")
    patient_age: int = Field(..., ge=0, le=120, description="Patient age in years")
    patient_income: float = Field(..., ge=0, description="Patient annual income in USD")
    claim_type: str = Field(..., description="Type of medical claim")
    provider_specialty: str = Field(..., description="Healthcare provider specialty")
    submission_method: str = Field(..., description="Claim submission method")

    @model_validator(mode="before")
    @classmethod
    def _normalize_pascal_case_aliases(cls, data: Any) -> Any:
        """Transparently maps PascalCase inputs to snake_case schema attributes."""
        if not isinstance(data, dict):
            return data
        normalized = dict(data)
        alias_map = {
            "ClaimAmount": "claim_amount",
            "PatientAge": "patient_age",
            "PatientIncome": "patient_income",
            "ClaimType": "claim_type",
            "ProviderSpecialty": "provider_specialty",
            "Cluster": "cluster",
            "ClaimSubmissionMethod": "submission_method",
            "SubmissionMethod": "submission_method",
            "ClaimDate": "claim_date",
        }
        for src_key, dst_key in alias_map.items():
            if dst_key not in normalized and src_key in normalized:
                normalized[dst_key] = normalized[src_key]
        return normalized
```

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approach-3-Agentic-AI/app/services/xai_service.py`
