# Tier-2 Decision Model, Explainable AI (XAI), and SQLite Architecture

[Documentation index](../../../../Approch-1/documentation/README.md)

## 1. Overview
In healthcare insurance claim processing, statistical machine learning models cannot single-handedly drive claim denials without exposing the payer to substantial legal and regulatory exposure under HIPAA, the False Claims Act, and the Patient Protection and Affordable Care Act. Approach 1 introduces a **Tier-2 Decision Intelligence Architecture** combining:

1. **Local Instance-Level Explainability (XAI):** Feature attribution vectors explaining why a claim was flagged or cleared.
2. **LLM Decision Agent via OpenRouter:** Synthesizes tabular features, ML model consensus probabilities, and clinical context into formal medical adjudication verdicts.
3. **Clinical Heuristic Decision Engine:** Deterministic rule-based fallback ensuring zero downtime when offline or when API keys are not supplied.
4. **Relational SQLite Claims Registry (`claims_decision.db`):** Complete persistent audit trail of claims, multi-model predictions, and adjudication logs.

---

## 2. Multi-Provider Resilient LLM Decision Architecture

The Decision Model incorporates an enterprise-grade failover cascade across multiple providers and key pools, guaranteeing 100% operational uptime:

```mermaid
flowchart TD
    Claim["Incoming Claim Telemetry"] --> Prep["29-Feature Preprocessor"]
    Prep --> ML["6-Model Ensemble Inference\n(LR, RF, XGB, SVM, GB, MLP)"]
    ML --> XAI["XAI Waterfall Attribution\n(Instance vs Population Mean)"]
    XAI --> Cascade["Multi-Provider Cascade Dispatcher"]

    Cascade --> Stage1["Stage 1: OpenRouter Key Pool\n(6 Pooled Keys, Auto-Rotate on 429)"]
    Stage1 -- "200 OK" --> Verdict["Structured JSON Adjudication Verdict"]
    Stage1 -- "Timeout / 429" --> Stage2["Stage 2: Groq High-Speed Engine\n(5 Pooled Keys, Qwen/Llama <1s)"]
    
    Stage2 -- "200 OK" --> Verdict
    Stage2 -- "Unavailable" --> Stage3["Stage 3: Fireworks AI Engine\n(2 Pooled Keys)"]
    
    Stage3 -- "200 OK" --> Verdict
    Stage3 -- "Unavailable" --> Stage4["Stage 4: Clinical Heuristic Engine\n(Deterministic Local Fallback)"]
    
    Stage4 --> Verdict
    Verdict --> DB["SQLite Audit Ledger\n(claims_decision.db)"]
    Verdict --> UI["Interactive Web Dashboard\n(http://127.0.0.1:8001)"]
```

> [!NOTE]
> **Updated 4-Provider Cascade (`src/config.py` & `src/decision_model.py`):** In the current implementation, `ClaimDecisionModel` actively cascades across **OpenRouter $\rightarrow$ Groq $\rightarrow$ Google Gemini (`gemini-3.5-flash-lite`) $\rightarrow$ Fireworks $\rightarrow$ Local Clinical Heuristic Policy**, with `DECISION_REQUEST_TIMEOUT_SECONDS=25.0`, `DECISION_TOTAL_BUDGET_SECONDS=45.0`, `DECISION_MAX_KEYS_PER_PROVIDER=3`, `OPENROUTER_ALLOW_PAID=false`, and `180s` cooldown circuit breakers. Legacy `.env` / Gemini `2.0-flash` references below are kept for historical context.

### Configuration (`.env` & `src/config.py`)
`src/config.py` dynamically loads API key pools and model defaults from `Approch-1/.env` (note: `ClaimDecisionModel` currently executes Stages 1–4 OpenRouter $\rightarrow$ Groq $\rightarrow$ Fireworks $\rightarrow$ Clinical Heuristic with 180s circuit breakers; `GEMINI_*` settings are also declared in `src/config.py`):
```env
# OpenRouter Multi-Key Pool
OPENROUTER_API_KEY=<REDACTED>
OPENROUTER_FALLBACK_KEY=<REDACTED>
OPENROUTER_KEY_POOL=<REDACTED_COMMA_SEPARATED_KEYS>
OPENROUTER_MODEL=openrouter/free
OPENROUTER_FALLBACK_MODEL=nvidia/nemotron-3.5-lightning:free

# Groq High-Speed Inference Pool
GROQ_API_KEY=<REDACTED>
GROQ_KEY_POOL=<REDACTED_COMMA_SEPARATED_KEYS>
GROQ_MODEL=qwen/qwen3.8-27b
GROQ_FALLBACK_MODEL=openai/gpt-oss-120b

> [!NOTE]
> **Updated Config & Prompt Sync (Verified 2026-11-11):** In [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), current defaults are `OPENROUTER_MODEL="openrouter/free"` (`OPENROUTER_FALLBACK_MODEL="nvidia/nemotron-3.5-lightning:free"`), `GROQ_MODEL="qwen/qwen3.8-27b"` (`GROQ_FALLBACK_MODEL="openai/gpt-oss-120b"`), and `GEMINI_MODEL="gemini-3.5-flash-lite"` via `https://generativelanguage.googleapis.com/v1beta/openai` (`DECISION_REQUEST_TIMEOUT_SECONDS=25.0`, `DECISION_TOTAL_BUDGET_SECONDS=45.0`, `OPENROUTER_ALLOW_PAID=false`). Multi-model scores passed to the prompt include all **6** fitted baseline models (including `DenseMLP`). Original snapshot lines are retained below.

# Google Gemini API Keys (declared in src/config.py)
GEMINI_API_KEY=<REDACTED>
GEMINI_KEY_POOL=<REDACTED_COMMA_SEPARATED_KEYS>
GEMINI_MODEL=gemini-2.0-flash

# Fireworks AI Inference Pool
FIREWORKS_API_KEY=<REDACTED>
FIREWORKS_KEY_POOL=<REDACTED_COMMA_SEPARATED_KEYS>
FIREWORKS_MODEL=accounts/fireworks/models/gpt-oss-120b

# Local SQLite Database
DATABASE_PATH=database/claims_decision.db
```

### Prompt Engineering Protocol
The decision agent receives a structured system prompt establishing it as a Senior Healthcare Fraud Investigator and Clinical Auditor. The prompt supplies:
- Patient demographics (Age, Gender, Marital Status, Annual Income, Employment)
- Claim attributes (Amount Billed, Provider Specialty, Claim Type, Submission Method, Cluster)
- Multi-model ML probabilities and optimal threshold decisions across all 5 classical models
- Top positive risk-elevating and negative protective XAI feature attributions

### Adjudication Verdict Schema
The agent returns an itemized JSON payload:
```json
{
  "verdict": "APPROVED" | "FLAGGED_FOR_INVESTIGATION" | "ESCALATED_TO_SIU" | "DENIED",
  "confidence_score": 0.95,
  "clinical_reasoning": "Clinical necessity and procedure coding alignment review",
  "financial_risk_assessment": "Analysis of dollar exposure and fee-schedule divergence",
  "flagged_indicators": ["List of suspicious billing anomalies"],
  "recommended_actions": ["Immediate audit actions for human investigators"]
}
```

### Graceful Fallback Engine
When `OPENROUTER_API_KEY` is not set or network calls fail, the `ClinicalHeuristicDecisionEngine` runs seamlessly. It inspects:
- Multi-model consensus risk score
- Financial burden ratio (`ClaimAmount / PatientIncome`)
- Specialty average billing benchmarks
- Age vs Procedure suitability

---

## 3. Explainable AI (XAI) Attribution

> [!NOTE]
> **Current Implementation (`src/xai.py`):** `explain_single_claim()` computes **grouped training-mean replacement** (`method="grouped_training_mean_replacement"`, `is_additive=False`, `is_causal=False`, reporting `interaction_residual`) across correlated one-hot/numeric field groups rather than weighted linear feature products `(x* - x_bar) * w_j`. When the optional `shap` package supports an estimator, `_optional_tree_shap()` returns true `TreeExplainer` values separately without relabeling replacement sensitivity as SHAP. The historical formula illustration below is preserved verbatim for context.

For any evaluated claim vector $x^*$, feature deviation from the baseline population mean $\bar{x}$ is scaled by model sensitivity weights:
$$\phi_j(x^*) = (x^*_j - \bar{x}_j) \cdot w_j$$

- **Positive Attributions ($\phi_j > 0$):** Features elevating fraud probability (e.g., Cluster 1 mapping, excessive claim amount, non-routine submission).
- **Negative Attributions ($\phi_j < 0$):** Protective features affirming legitimacy (e.g., routine pediatric care, modest billing amount, long-term employment).

The web interface visualizes these attributions via an interactive horizontal waterfall bar chart rendered with Chart.js.

---

## 4. SQLite Database Architecture (`claims_decision.db`)

The local relational database is stored in `Approch-1/database/claims_decision.db` (`1,089,536` bytes) and managed by `src/database.py` (`users`, `claims`, `evaluations`, `adjudication_audits`) plus `user_chat_logs` (created on router load in `src/auth_and_chat.py`).

```mermaid
erDiagram
    USERS ||--o{ CLAIMS : evaluates
    USERS ||--o{ USER_CHAT_LOGS : converses
    CLAIMS ||--o{ EVALUATIONS : scores
    CLAIMS ||--o| ADJUDICATION_AUDITS : adjudicates
    CLAIMS ||--o{ USER_CHAT_LOGS : contextualizes

    USERS {
        int id PK
        string username
        string full_name
        string role
        string email
        string password_hash
        string session_token
        timestamp last_login
    }
    CLAIMS {
        int id PK
        string claim_reference UK
        int user_id FK
        int patient_age
        string patient_gender
        real patient_income
        string provider_specialty
        string claim_type
        real claim_amount
        string claim_date
        int cluster
        int ground_truth_label
        int is_mock_sample
        string billing_pdf_path
        string patient_name
        string hospital_name
        string physician_name
        string city
        text agentic_audit_json
    }
    EVALUATIONS {
        int id PK
        int claim_id FK
        string model_name
        real fraud_probability
        int predicted_class
        real threshold
        real latency_ms
    }
    ADJUDICATION_AUDITS {
        int id PK
        int claim_id FK
        string verdict
        real confidence_score
        string engine
        text clinical_reasoning
        text financial_risk_assessment
        text flagged_indicators_json
        text recommended_actions_json
        text xai_attributions_json
    }
    USER_CHAT_LOGS {
        int id PK
        int user_id FK
        string target_scope
        text user_message
        int claim_id FK
        text responses_json
        timestamp created_at
    }
```

---

## 5. Dedicated Web Application

A dedicated, separate FastAPI web application (`41` routes total: `33` in `webapp/app.py` + `8` in `src/auth_and_chat.py`) is provided under `Approch-1/webapp/`:
- **Server:** Python FastAPI + Uvicorn (`1,290` lines in `webapp/app.py`, `571` lines in `src/auth_and_chat.py`)
- **Frontend:** Offline bundled Tailwind CSS (`static/app.css`), Chart.js 4.4.8, Font Awesome 6.4.0, and `static/research.js` (`webapp/templates/index.html`, `3,490` lines, `253,825` bytes)
- **Default Port:** `http://127.0.0.1:8001` (`WEBAPP_PORT=8001`, demo login toggle `ENABLE_DEMO_LOGIN=true` for `dev_auditor`, `SESSION_TTL_HOURS=12`)
- **Features:**
  - PBKDF2-HMAC-SHA256 user authentication (`hf_session` cookie) and personal evaluation/chat history
  - One-click sample loaders (Routine Legitimate, Inpatient Fraud, Billing Anomaly, ER Legitimate)
  - Interactive claim parameter input form & bi-modal inspection across `100` core benchmark PDFs in `database/benchmark_bills/` plus `50` supplementary Indian cohort PDFs in `benchmark_bills/extra_cohort/`
  - Multi-model comparison card grid (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`) + cross-paradigm Approach 2 DL & Approach 3 Agentic consensus
  - Interactive XAI waterfall risk chart & Decision Agent Clinical Rationale / SIU Action Protocol panel
  - Conversational **"Talk with All Models"** panel (`POST /api/chat` persisted to `user_chat_logs`)
  - Real-time SQLite claims audit registry table (`claims_decision.db`, `1,089,536` bytes)
