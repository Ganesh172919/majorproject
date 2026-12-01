# Approach 3: Agentic AI Orchestration & Clinical Chain-of-Custody

## 1. Architectural Philosophy and Lead Authorship

Approach 3 introduces an autonomous, multi-agent AI framework designed to provide an immutable forensic audit trail for insurance claim adjudication.
- **Lead Developer:** B. Varshith (Roll No. 23BDS011)
- **Collaborators:** J. Ganesh (23BDS024), M. Jagadeshwar (23BDS033)
- **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)
- **Institution:** Indian Institute of Information Technology (IIIT) Dharwad
- **Directory Root:** `Approach-3-Agentic-AI/`

### The Need for Agentic AI in Healthcare
Traditional machine learning systems output a solitary scalar probability (e.g. $P(\text{Fraud}) = 0.82$). In healthcare adjudication, this is legally and operationally insufficient:
1. **No Chain-of-Custody:** An insurer cannot defend a claim denial in court without documenting which automated steps inspected the data.
2. **Brittle Pre-Processing:** Raw claims frequently contain clerical omissions, malformed ICD-10 strings, or impossible demographics that should be rejected during validation before passing to ML inference.
3. **Black-Box Opacity:** Regulatory compliance (CMS, HIPAA, GDPR) requires a step-by-step audit record of clinical reasoning.

Approach 3 decomposes the adjudication workflow into a cooperative pipeline of specialized agents:

```mermaid
sequenceDiagram
    autonumber
    actor Submitter as Hospital Billing Department
    participant Ingest as 1. Ingestion Agent
    participant Valid as 2. Validation Agent
    participant Scorer as 3. Risk-Scorer Agent
    participant Explainer as 4. XAI-Explainer Agent
    actor SIU as Special Investigations Unit (SIU)

    Submitter->>Ingest: Transmits raw claim JSON
    Note over Ingest: Normalizes schema, maps datatypes,<br/>assigns tracking UUID
    Ingest->>Valid: Hands off validated ingestion record
    Note over Valid: Verifies demographic constraints,<br/>checks CPT/ICD codes, flags edge cases
    Valid->>Scorer: Hands off sanitized clinical payload
    Note over Scorer: Computes multi-factor risk score<br/>and determines fraud classification
    Scorer->>Explainer: Passes risk score & prediction
    Note over Explainer: Extracts top feature weights,<br/>constructs natural-language audit trail
    Explainer->>SIU: Returns comprehensive Chain-of-Custody Report
```

---

## 2. The 6-Agent Chain-of-Custody Pipeline (Originally 4 Stages)

> [!NOTE]
> `v0.2.0` (`Approach-3-Agentic-AI/app/api/predict.py`, `188` lines) and Node fallback (`backend/node-api/src/agentic/predict.ts`, `181` lines) now execute **6 stages** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`), timing each step with `time.perf_counter()` (`latency_ms`) and checking `KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, and `patient_income <= 0` (`status="completed_with_warnings"` when warned).

### Stage 1: Ingestion Agent (`ingestion`)
- **Primary Role:** Serves as the intake gatekeeper for incoming electronic claim filings.
- **Operations:**
  - Enforces schema conformity against the defined `ClaimInput` Pydantic model.
  - Normalizes temporal dates to ISO-8601 strings (`YYYY-MM-DD`).
  - Formats monetary values to two decimal float precision.
  - Generates a unique transaction identifier (`agent_id`) to track the claim across the enterprise.

### Stage 2: Validation Agent (`validation`)
- **Primary Role:** Clinical consistency and integrity verification.
- **Operations:**
  - Evaluates demographic constraints: $0 \le \text{PatientAge} \le 120$.
  - Validates medical specialty against accredited categories (`Cardiology`, `General Practice`, `Neurology`, `Orthopedics`, `Pediatrics`).
  - Cross-references diagnosis and procedure codes to confirm structural validity.
  - Generates a signed validation timestamp and attaches audit logs.

### Stage 3: Risk-Scorer Agent (`risk-scorer`)
- **Primary Role:** Quantitative risk evaluation and fraud classification.
- **Operations:**
  - Evaluates multi-factor risk by synthesizing financial magnitude, patient age, income, and cluster risk parameters.
> [!NOTE] Updated 6-Agent Chain & 6-Rule Deterministic Risk-Scorer (`v0.2.0` `predict.py`, `xai_service.py` & Node Fallback)
> `Approach-3-Agentic-AI/app/api/predict.py` (`188` lines, exposed via `app/main.py` `version="0.2.0"` at `POST :8020/agentic/predict/` and `/agentic/predict` alongside `GET :8020/health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`) executes the full **6-agent chain** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`): `validation` checks `KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, and `patient_income <= 0` (`status="completed_with_warnings"` when warned); `_evaluate_clinical_rules` and `backend/node-api/src/agentic/predict.ts` (`evaluateClinicalRulesFallback`) evaluate 6 deterministic clinical/economic policy rules: `INCOME_RATIO_EXTREME` (`HIGH`, claim `>= 20%` of annual income) or `INCOME_RATIO_ELEVATED` (`MEDIUM`, `12.5%–20%`), `SPECIALTY_AGE_MISMATCH` (`HIGH`, `Pediatrics` for `patient_age >= 19`), `ROUTINE_BILLING_SPIKE` (`HIGH`, `Routine` `>= $6,500`), `EMERGENCY_UNDER_BILLING` (`MEDIUM`, `Emergency` `< $200`), `HIGH_VALUE_LOW_INCOME` (`HIGH`, income `<= $53,000` and claim `>= $6,000`), and `MANUAL_PAPER_HIGH_VALUE` (`MEDIUM`, `Paper` `>= $8,000`). The score is `min(0.05 + high_hits*0.28 + med_hits*0.14, 0.96)` (`"Fraud"` at `>= 0.5`). `ClaimInput` uses `ConfigDict(extra="allow", populate_by_name=True)` with `_normalize_pascal_case_aliases` and optional `cluster` / `claim_date`; `decision-policy` sets `review_route` (`ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`), `audit` records `requires_human_review: True`, and `AgentResponse` returns `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`. In `services/xai_service.py` (`80` lines), `XAIExplainer.explain_prediction(input_data, findings=None)` computes proportional cap `scale` using `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, and `RULE_FEATURES`, returning `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`, while `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` derives 12-char SHA-256 `id` values using `time.time_ns()`. Cohort metrics are saved in `evaluation/agentic_cohort_metrics.json`. The earlier illustrative formula is preserved below.

  - Calculates the bounded continuous fraud score:
    $$S_{\text{fraud}} = \min\left(\max\left(0.01 \cdot \text{ClaimAmount} + 0.005 \cdot \text{PatientAge} - 2.0, \, 0.0\right), \, 1.0\right)$$
  - Maps score to binary verdict: If $S_{\text{fraud}} > 0.50 \implies \text{"Fraud"}$, else $\text{"Legitimate"}$.
  - Emits risk score to the chain-of-custody bus.

### Stage 4: XAI-Explainer Agent (`xai-explainer`)
- **Primary Role:** Forensic transparency and explainability generation.
- **Operations:**
  - Identifies which specific input features drove the risk evaluation (`XAIExplainer.explain_prediction(input_data, findings=None)` using `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, `RULE_FEATURES`, and proportional cap `scale` to return `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`).
  - Synthesizes feature attributions into a structured dictionary and explanatory rule contributions.
  - Passes findings forward to policy routing and final audit sealing.

### Stage 5: Decision-Policy Agent (`decision-policy`)
- **Primary Role:** Escalation triage and review routing.
- **Operations:**
  - Sets `review_route` to `"ESCALATE_TO_SIU"` when `fraud_score >= 0.75`, `"MANUAL_REVIEW"` when clinical `findings` are present, or `"ROUTINE_REVIEW"` otherwise.

### Stage 6: Audit Agent (`audit`)
- **Primary Role:** Bounded immutable chain-of-custody persistence.
- **Operations:**
  - Appends a 12-character SHA-256 `audit_id` record (hashed via `time.time_ns()`) into `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` with `requires_human_review: True`.
  - Finalizes `AgentResponse` (`model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), `agent_id=f"agent-chain-{audit_id}"`).

---

## 3. Pydantic Schemas & Wire Contracts

The Agentic microservice enforces strict type validation using Pydantic:

### Ingestion Schema (`ClaimInput`)
```python
class ClaimInput(BaseModel):
    claim_amount: float = Field(..., description="Claim amount in USD")
    patient_age: int = Field(..., description="Patient age in years")
    patient_income: float = Field(..., description="Patient annual income in USD")
    claim_type: str = Field(..., description="Type of medical claim")
    provider_specialty: str = Field(..., description="Healthcare provider specialty")
    cluster: Optional[int] = Field(default=None, description="Optional cohort cluster metadata")
    submission_method: str = Field(..., description="Claim submission method")
    diagnosis_codes: Optional[List[str]] = Field(None, description="ICD-10 diagnosis codes")
    procedure_codes: Optional[List[str]] = Field(None, description="Procedure codes")
```

### Response Schema (`AgentResponse`)
```python
class AgentResponse(BaseModel):
    prediction: str
    fraud_score: float
    model_name: str
    feature_count: int
    agent_id: str
    audit_trail: List[Dict[str, Any]]
```

### Immutable Audit Trail Structure
Each entry in the `audit_trail` represents an irreversible stage execution:
```json
[
  {
    "agent": "ingestion",
    "status": "completed",
    "timestamp": "2026-01-01T00:00:00Z"
  },
  {
    "agent": "validation",
    "status": "completed",
    "timestamp": "2026-01-01T00:00:01Z"
  },
  {
    "agent": "risk-scorer",
    "status": "completed",
    "score": 0.96,
    "timestamp": "2026-11-11T00:00:02Z"
  },
  {
    "agent": "xai-explainer",
    "status": "completed",
    "features": {
      "claim_amount": 15400.0,
      "patient_age": 62
    },
    "timestamp": "2026-01-01T00:00:03Z"
  }
]
```

---

## 4. Frontend & Gateway Integration Architecture

The Agentic AI pipeline is seamlessly integrated across the full-stack web platform:
1. **Node.js Express Gateway (`backend/node-api/src/agentic/predict.ts`):** Exposes `POST /agentic/predict`, normalizing PascalCase/snake_case payloads, proxying `http://127.0.0.1:8020/agentic/predict`, and falling back to a 6-stage deterministic `evaluateClinicalRulesFallback` parity chain (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`, `decision-policy`, `audit`) using `min(0.05 + highHits*0.28 + medHits*0.14, 0.96)`.
2. **React Dashboard (`frontend/src/pages/AgenticPage.tsx`):**
   - Renders interactive step cards (`AgentCard.tsx`) representing each of the four agents.
   - Displays real-time status spinners and completion badges.
   - Embeds `ScoreGauge.tsx` to visualize the overall claim risk score.
   - Renders chronological timeline nodes (`AuditTrail.tsx`) detailing timestamps, agent identifiers, and feature contributions.
   - Embeds `ChatBox.tsx`, enabling auditors to converse with an AI copilot regarding the claim's forensic findings.

---

## 5. Comprehensive Directory & File Inventory for Approach 3

### Core Application (`Approach-3-Agentic-AI/`)
- `run_agentic.py`: Uvicorn runner initiating the standalone FastAPI agentic service (`11` lines; uses `AGENTIC_HOST` defaulting to `"127.0.0.1"` and `AGENTIC_PORT` defaulting to `"8020"`, printing `"A bounded audit log (last 500 entries) is kept for agent actions"` — previously `host="0.0.0.0"`). (Note: `backend/node-api/src/agentic/predict.ts` also exposes an identical schema in-process at `POST /agentic/predict` on port `3000`, while the React UI renders a 6-specialist agent card view.)
- `requirements.txt`: Lightweight dependency manifest (`fastapi`, `uvicorn`, `pydantic`, `numpy`).
- `docs/README.md`: Architecture overview and integration guidelines for Approach 3.

### Internal Application Modules (`Approach-3-Agentic-AI/app/`)
- `__init__.py`: Package initialization.
- `main.py`: FastAPI application entry point (`35` lines, `version="0.2.0"`), restricted CORS middleware (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`), non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`), router mounting, and `GET /health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`.
- `api/predict.py`: Core routing logic (`188` lines in `v0.2.0`, expanded from `6,714` B / `135` lines) containing the `ClaimInput` and `AgentResponse` Pydantic models, 6-agent orchestration chain (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`), `validation` checks (`KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, `patient_income <= 0` -> `status="completed_with_warnings"`), `decision-policy` routing (`review_route`: `ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`), `audit` flag (`requires_human_review: True`), and response metadata (`model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), `agent_id=f"agent-chain-{audit_id}"`).
- `services/xai_service.py`: Explainable AI and audit service (`80` lines in `v0.2.0`, expanded from `1,290` B / `43` lines) computing exact additive rule attribution (`BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, `RULE_FEATURES`, proportional cap `scale` -> `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`) plus a bounded audit ring buffer `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` using `time.time_ns()` for 12-char SHA-256 `id`.

### Architecture Documentation & Cohort Evaluation (`Approach-3-Agentic-AI/documentation/` & `evaluation/`)
- `documentation/README.md` (`3,839` B, `44` lines): Detailed walkthrough of the `:8020` standalone pipeline, the 7-tool orchestrator in [`Approch-1/src/agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py), 6 clinical rules, and `agentic_cohort_metrics.json`.
- `evaluation/README.md` (`2,186` B): Evaluation report covering the `n=50` Indian clinical cohort (`25` Legit / `25` Fraud, stored F1 `1.0`, `0.107 ms`, Tier-2 `21` APPROVED / `6` FLAGGED / `23` SIU), `n=100` Mock cohort (`50`/`50`, 7-tool F1 `1.0`, Tier-2 `37`/`14`/`49`), and standalone `TestClient` checks (`0.05` Legit / `0.96` Fraud).
- `evaluation/agentic_cohort_metrics.json` (`1,760` B, `54` lines): Machine-readable cohort evaluation payload.
- `evaluation/approach3_cohort_summary.png` (`180,474` B): Visual cohort risk distribution and Tier-2 triage chart.

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approach-3-Agentic-AI/documentation/README.md`, `Approach-3-Agentic-AI/evaluation/README.md`, `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`.
