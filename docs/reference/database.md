---
title: "Database Reference: SQLite Audit Schema & Fallback Store"
description: "Complete schema specifications, ASCII relational diagrams, DDL implementations, and indexes for SQLite and Node.js persistence layers."
quadrant: reference
audience: [developer, backend-engineer, database-admin, auditor]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/database.py", "Approch-1/database/claims_decision.db", "backend/node-api/src/routes/auth.ts"]
---

# Database Reference: SQLite Audit Schema & Fallback Store

This document specifies the persistence architecture of the platform, including the primary SQLite database (`Approch-1/database/claims_decision.db`) and the Node.js standalone fallback file store.

---

## 1. Database Schema & Index Topology (ASCII View)

```
===================================================================================================================
                                      RELATIONAL PERSISTENCE TOPOLOGY (ASCII)
===================================================================================================================

  +─────────────────────────────────────────────────────────────+
  | TABLE: user_accounts                                        |
  +─────────────────────────────────────────────────────────────+
  | PK  id             : INTEGER (Autoincrement)                |
  | UK  username       : TEXT (Indexed, Case-Insensitive)       |
  |     password_hash  : TEXT (PBKDF2-HMAC-SHA256, 600k iters)  |
  |     salt           : TEXT (16-byte random hex)              |
  |     role           : TEXT ('approach_1_lead', 'auditor'...) |
  |     full_name      : TEXT                                   |
  |     created_at     : DATETIME (CURRENT_TIMESTAMP)           |
  +──────────────────────────────┬──────────────────────────────+
                                 │
                                 │ 1-to-Many
                                 ▼
  +─────────────────────────────────────────────────────────────+
  | TABLE: claims_audit                                         |
  +─────────────────────────────────────────────────────────────+
  | PK  id                  : INTEGER (Autoincrement)           |
  | IX  claim_id            : TEXT (Indexed)                    |
  |     patient_id          : TEXT                              |
  |     provider_id         : TEXT                              |
  |     claim_amount        : REAL                              |
  |     verdict             : TEXT ('APPROVED', 'DENIED'...)    |
  |     fraud_score         : REAL                              |
  |     model_used          : TEXT ('XGBoost', 'Agent-K'...)    |
  |     llm_reasoning       : TEXT                              |
  |     xai_attribution_json: TEXT                              |
  | IX  created_at          : DATETIME (Indexed)                |
  +──────────────────────────────┬──────────────────────────────+
                                 │
                                 │ References
                                 ▼
  +─────────────────────────────────────────────────────────────+
  | TABLE: benchmark_cases                                      |
  +─────────────────────────────────────────────────────────────+
  | PK  id                  : INTEGER (Autoincrement)           |
  | UK  case_code           : TEXT ('BENCH-1001' .. '1100')     |
  |     claim_data_json     : TEXT (Full input payload)         |
  |     ground_truth_label  : TEXT ('Legitimate', 'Fraud')      |
  |     provider_specialty  : TEXT                              |
  |     bill_pdf_path       : TEXT (Relative path to bill PDF)  |
  |     created_at          : DATETIME (CURRENT_TIMESTAMP)      |
  +─────────────────────────────────────────────────────────────+
===================================================================================================================
```

---

## 2. Persistence Engines Mindmap

```mermaid
mindmap
  root((Persistence Layer))
    ::icon(fa fa-database)
    Primary Relational DB
      SQLite 3 (claims_decision.db)
      user_accounts: PBKDF2 Password Hashing
      claims_audit: SIU Regulatory Audit Trail
      benchmark_cases: 100 Verified Ground Truth Cases
    Gateway Fallback Store
      Local JSON Store (os.tmpdir/node_auth.json)
      Scrypt Password Verification (16-byte salt)
      Evaluations History Array
      Chat Session Logs
    Model Checkpoints
      Scikit-learn Joblib (.joblib)
        XGBoost, Random Forest, SVM, DenseMLP
      PyTorch Checkpoint Tensors (.pt)
        TabTransformer, CNN1D, ResidualMLP, Autoencoder
    Static Benchmark Deliverables
      100 Synthetic Medical Invoices (PDF)
      Evaluation JSON Artifacts
```

---

## 3. SQLite DDL Implementation (`Approch-1/src/database.py`)

### 3.1 Table Creation Schema

```sql
-- Approch-1/src/database.py (Production DDL)

CREATE TABLE IF NOT EXISTS user_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'claims_adjuster',
    full_name TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS claims_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL,
    patient_id TEXT,
    provider_id TEXT,
    claim_amount REAL NOT NULL,
    verdict TEXT NOT NULL,
    fraud_score REAL NOT NULL,
    model_used TEXT NOT NULL,
    llm_reasoning TEXT,
    xai_attribution_json TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS benchmark_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_code TEXT UNIQUE NOT NULL,
    claim_data_json TEXT NOT NULL,
    ground_truth_label TEXT NOT NULL,
    provider_specialty TEXT NOT NULL,
    bill_pdf_path TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_claims_audit_claim_id ON claims_audit(claim_id);
CREATE INDEX IF NOT EXISTS idx_claims_audit_created_at ON claims_audit(created_at);
CREATE INDEX IF NOT EXISTS idx_benchmark_cases_specialty ON benchmark_cases(provider_specialty);
```

---

## 4. Node.js Standalone Fallback Store

When Port `:8001` is temporarily suspended, the Express Gateway maintains continuity using an isolated scrypt-encrypted JSON store at:
`path.join(os.tmpdir(), "iiitdwd_fraud_node_auth.json")`.

### JSON Fallback Schema

```json
{
  "users": [
    {
      "id": 1,
      "username": "demo_user",
      "email": "demo@iiitdwd.ac.in",
      "full_name": "Demo Adjudicator",
      "role": "claims_adjuster",
      "password_hash": "a1b2c3...:d4e5f6...",
      "created_at": "2026-11-11T12:00:00.000Z"
    }
  ],
  "evaluations": [
    {
      "id": "eval-94812",
      "username": "demo_user",
      "paradigm": "deep_learning",
      "model_name": "TabTransformer",
      "prediction": "Fraud",
      "fraud_score": 0.9091,
      "claim_amount": 7450.00,
      "patient_age": 48,
      "provider_specialty": "Cardiology",
      "claim_type": "Routine",
      "created_at": "2026-11-11T12:05:00.000Z"
    }
  ],
  "chats": []
}
```

---

## 5. Audit Compliance & Regulatory Retention Queries

### Retrieve SIU Escalation Audit Trail

```sql
SELECT 
    ca.id,
    ca.claim_id,
    ca.claim_amount,
    ca.fraud_score,
    ca.model_used,
    ca.verdict,
    ca.created_at
FROM claims_audit ca
WHERE ca.verdict = 'ESCALATED_TO_SIU'
ORDER BY ca.created_at DESC
LIMIT 50;
```

**Evidence:** `Approch-1/src/database.py`, `Approch-1/database/claims_decision.db`, `backend/node-api/src/routes/auth.ts`
