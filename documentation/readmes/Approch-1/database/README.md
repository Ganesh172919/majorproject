# Approach 1 Relational Auditing Database (`Approch-1/database/`)

## 1. Directory Overview & Relational Architecture

This directory houses the relational persistence layer for Approach 1, backed by SQLite (`claims_decision.db`). It records every evaluated claim, algorithmic prediction, local XAI Shapley attribution, document verification check, and clinical adjudication reasoning verdict.

```mermaid
erDiagram
    CLAIMS ||--o{ ADJUDICATIONS : receives
    CLAIMS ||--o{ AUDIT_LOGS : tracks
    ADJUDICATIONS ||--o{ XAI_ATTRIBUTIONS : contains

    CLAIMS {
        string claim_id PK
        float claim_amount
        date claim_date
        int patient_age
        string patient_gender
        string provider_specialty
        float patient_income
        string claim_type
        string submission_method
        int cluster
        string status
    }

    ADJUDICATIONS {
        int adjudication_id PK
        string claim_id FK
        string model_name
        float fraud_score
        string risk_tier
        string verdict
        text reasoning
        string provider_used
        timestamp created_at
    }

    XAI_ATTRIBUTIONS {
        int attribution_id PK
        int adjudication_id FK
        string feature_name
        float shap_value
        float feature_value
    }

    AUDIT_LOGS {
        int log_id PK
        string claim_id FK
        string action
        string performed_by
        timestamp timestamp
        text details
    }
```

---

## 2. Directory Contents & Artifacts

- [`claims_decision.db`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/database/claims_decision.db): The persistent SQLite database binary (`1,093,632` bytes) storing historical claim evaluations, user accounts (`PBKDF2-HMAC-SHA256` hashed passwords + `session_token` authentication), `user_chat_logs` (created by [`auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py)), benchmark records (`100` synthetic + `50` Indian Agentic cases), and audit logs.
- `benchmark_bills/`: Subfolder holding `100` core `BILL_BENCH-*.pdf` hospital bills at the top level plus `50` supplementary `BILL_IND-AG-*.pdf` PDFs in `benchmark_bills/extra_cohort/` (plus `README.md`) used for automated testing and bi-modal PDF verification.
- `dossiers/`: Storage location for compiled forensic audit dossiers emitted by `dossier_generator.py`.
- Managed programmatically via [`Approch-1/src/database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/database.py) (`608` lines) and [`Approch-1/src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py) (`571` lines).
