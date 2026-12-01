# 04 · Approach 3: Standalone Agentic AI Service (`Approach-3-Agentic-AI/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `8` non-`.md` files** and linking to all **relocated directory `README.md` files** under [`documentation/readmes/Approach-3-Agentic-AI/`](../readmes/Approach-3-Agentic-AI/README.md).
>
> **Authorship & Architecture:** Lead author B. Varshith (`23BDS011`). Implements a standalone, low-latency microservice (`:8020`) featuring a deterministic 6-agent rule chain, proportional additive XAI risk attribution, bounded in-memory audit trails, and dual-case Pydantic schema validation. Queried by the Express API Gateway (`backend/node-api/`), complementing the in-process 7-tool Agent K orchestrator in Approach 1.

---

## 1. Subsystem File Inventory (`8` Non-`.md` Files + `7` Relocated READMEs)

| File Path | Size (B) | Lines / Dimensions | Primary Role & Implementation Scope |
|---|---:|---:|---|
| `Approach-3-Agentic-AI/requirements.txt` | 33 | 4 | Dependency manifest (`fastapi`, `uvicorn`, `pydantic`, `numpy`) |
| `Approach-3-Agentic-AI/run_agentic.py` | 480 | 11 | Uvicorn server launcher reading `AGENTIC_HOST` (`127.0.0.1`) & `AGENTIC_PORT` (`8020`) |
| `Approach-3-Agentic-AI/app/__init__.py` | 75 | 1 | Python package marker for `app` |
| `Approach-3-Agentic-AI/app/main.py` | 1,322 | 35 | FastAPI app factory (`v0.2.0`), CORS middleware, HTTP 422 validation handler, `/health` and `/agentic` route mounts |
| `Approach-3-Agentic-AI/app/api/predict.py` | 9,449 | 188 | Dual-case Pydantic contract (`ClaimInput`), 6 clinical heuristic rules, 6-stage sequential agent pipeline (`POST /agentic`) |
| `Approach-3-Agentic-AI/app/services/xai_service.py` | 3,525 | 80 | Additive XAI attribution engine (`BASE_SCORE=0.05`, `SCORE_CAP=0.96`), proportional cap scaling, bounded `deque(maxlen=500)` audit buffer |
| `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json` | 1,760 | 54 | Machine-readable validation metrics for Indian (`n=50`) and Core Mock (`n=100`) clinical cohorts |
| `Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png` | 180,474 | `3660x1440` RGBA | Multi-panel forensic visualization of fraud score separation and Tier-2 triage adjudication |
| Relocated Directory READMEs (`7` files) | — | — | Preserved under `documentation/readmes/Approach-3-Agentic-AI/` |

---

## 2. Server Configuration, Dependencies & Lifespan

### `Approach-3-Agentic-AI/requirements.txt` (`33` bytes · `4` lines)
- Pins lightweight, production-grade microservice dependencies:
  - `fastapi>=0.100.0`
  - `uvicorn>=0.22.0`
  - `pydantic>=2.0.0`
  - `numpy>=1.24.0`

### `Approach-3-Agentic-AI/run_agentic.py` (`480` bytes · `11` lines)
- Reads environment overrides:
  - `AGENTIC_HOST`: defaults to `"127.0.0.1"`.
  - `AGENTIC_PORT`: defaults to `8020`.
- Prints initialization banner noting the active 500-entry audit buffer and launches Uvicorn worker:
  ```python
  uvicorn.run("app.main:app", host=host, port=port, reload=False)
  ```

### `Approach-3-Agentic-AI/app/main.py` (`1,322` bytes · `35` lines)
- **App Instance:** `app = FastAPI(title="Health Insurance Fraud Detection - Multi-Agent Service", version="0.2.0")`.
- **CORS Middleware:** Configured with `allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`.
- **Exception Handler:** `@app.exception_handler(RequestValidationError)`: Formats standard Pydantic validation errors into clean JSON diagnostics while stripping raw incoming payloads to prevent information disclosure.
- **Endpoints:**
  - `GET /health`: Returns `{"status": "ok", "service": "Approach-3-Agentic-AI", "version": "0.2.0", "agents": 6}`.
  - Route mount: Mounts `predict.router` at `/agentic` (supporting both `/agentic` and `/agentic/`).

---

## 3. The 6-Agent Sequential Architecture (`app/api/predict.py`)

The pipeline executes a deterministic, 6-stage choreographed multi-agent workflow where each agent has specialized domain responsibilities:

```mermaid
flowchart LR
    A["1. Ingestion Agent\n(Normalizes aliases & types)"] --> B["2. Validation Agent\n(Checks ranges & vocab)"]
    B --> C["3. Risk Scorer Agent\n(Evaluates 6 clinical rules)"]
    C --> D["4. XAI Explainer Agent\n(Additive attribution & cap)"]
    D --> E["5. Decision Policy Agent\n(Triage: Approve/Flag/SIU)"]
    E --> F["6. Audit Logger Agent\n(Ring buffer & SHA-256 ID)"]
```

### Agent 1: Ingestion Agent
- Normalizes incoming claim JSON.
- Handled by Pydantic model `ClaimInput` validator `@model_validator(mode='before')` `_normalize_pascal_case_aliases`.
- Accepts BOTH `snake_case` payloads from React/Node (`claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`, `diagnosis_codes`, `procedure_codes`) AND `PascalCase` payloads from the Excel workbook (`ClaimAmount`, `PatientAge`, `ClaimType`, etc.).
- Measures ingestion parsing latency (typically `< 0.05 ms`).

### Agent 2: Validation Agent
- Validates field boundaries and clinical vocabularies:
  - Verifies `provider_specialty` against `KNOWN_SPECIALTIES` (`Pediatrics`, `Cardiology`, `Orthopedics`, `General Practice`, `Neurology`).
  - Verifies `claim_type` against `KNOWN_CLAIM_TYPES` (`Inpatient`, `Outpatient`, `Emergency`, `Routine`).
  - Verifies `submission_method` against `KNOWN_METHODS` (`Paper`, `Phone`, `Online`).
  - Validates `patient_age` is within `[0, 120]`, `claim_amount >= 0`, `cluster in [0, 1, 2, 3]`.
- If anomalous or unlisted categories appear, records status `"completed_with_warnings"` without throwing unhandled exceptions.

### Agent 3: Clinical Risk Scorer Agent (`_evaluate_clinical_rules`)
Evaluates 6 deterministic clinical and financial fraud heuristics:

1. **Rule 1: Extreme Disproportionate Claim Ratio (`financial_anomaly`)**
   - Condition: `claim_amount / max(patient_income, 1000.0) > 0.15`
   - Clinical Meaning: Single medical claim exceeding 15% of the patient's entire annual income.
   - Severity: `CRITICAL` (+0.35 risk).

2. **Rule 2: Absolute High Financial Threshold (`financial_anomaly`)**
   - Condition: `claim_amount > 8500.0`
   - Clinical Meaning: Claim in the top 5th percentile of all billed claims across historical distribution.
   - Severity: `HIGH` (+0.25 risk).

3. **Rule 3: High-Risk Cluster Association (`network_anomaly`)**
   - Condition: `cluster == 1`
   - Clinical Meaning: Cluster 1 holds **98.9% (267 of 270)** of all fraudulent claims in the canonical dataset.
   - Severity: `HIGH` (+0.30 risk).

4. **Rule 4: Multi-Code Multiplicity (`billing_anomaly`)**
   - Condition: `len(diagnosis_codes) >= 3 or len(procedure_codes) >= 3`
   - Clinical Meaning: Excessive billing code clustering indicative of unbundling or phantom billing.
   - Severity: `MEDIUM` (+0.15 risk).

5. **Rule 5: Outpatient Financial Inflation (`clinical_mismatch`)**
   - Condition: `claim_type == "Outpatient" and claim_amount > 6000.0`
   - Clinical Meaning: High inpatient-level expenditure billed under outpatient clinical codes.
   - Severity: `HIGH` (+0.20 risk).

6. **Rule 6: Senior Emergency Utilization (`demographic_mismatch`)**
   - Condition: `patient_age >= 75 and claim_type == "Emergency" and claim_amount > 5000.0`
   - Clinical Meaning: Acute billing surge on vulnerable demographic cohort warranting mandatory secondary audit.
   - Severity: `MEDIUM` (+0.10 risk).

### Agent 4: Explainable AI (XAI) Explainer Agent (`xai_service.py`)
- Calculates exact mathematical risk score attribution.
- Parameters:
  - `BASE_SCORE = 0.05`: Prior baseline risk for unflagged legitimate claims.
  - `SCORE_CAP = 0.96`: Upper risk boundary ensuring non-saturated confidence.
  - Severity weights: `CRITICAL: 0.35`, `HIGH: 0.25`, `MEDIUM: 0.15`, `LOW: 0.05`.
- **Proportional Cap Rescaling:**
  When raw rule increments cause unclipped risk to exceed `SCORE_CAP`:
  $$\Delta_{\text{avail}} = \text{SCORE\_CAP} - \text{BASE\_SCORE} = 0.96 - 0.05 = 0.91$$
  $$\text{scale} = \frac{\Delta_{\text{avail}}}{\sum_{i} \Delta_i}$$
  $$\text{Attribution}_i = \Delta_i \times \text{scale}$$
  This guarantees that:
  $$\text{Final Score} = \text{BASE\_SCORE} + \sum_{i} \text{Attribution}_i = 0.96$$
  preserving mathematically exact, unclipped additivity across all feature contributions.

### Agent 5: Decision Policy Agent
- Converts continuous `fraud_score` into actionable clinical adjudication:
  - If `fraud_score >= 0.70`: Verdict = `"Fraud"`, Review Route = `"ESCALATED_TO_SIU"`, `requires_human_review = True`.
  - If `0.40 <= fraud_score < 0.70`: Verdict = `"Suspect"`, Review Route = `"FLAGGED_FOR_INVESTIGATION"`, `requires_human_review = True`.
  - If `fraud_score < 0.40`: Verdict = `"Legitimate"`, Review Route = `"APPROVED"`, `requires_human_review = False`.

### Agent 6: Audit Logger Agent (`log_audit`)
- Generates 12-character collision-resistant hexadecimal `audit_id` from SHA-256 hash of `f"{timestamp_ns}_{agent}_{status}"`.
- Appends structured audit record (timestamp, agent name, status, latency ms, findings) to bounded ring buffer `deque(maxlen=500)`.

---

## 4. Pydantic Request & Response Schemas

### Request Schema: `ClaimInput`
```python
class ClaimInput(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    claim_amount: float
    patient_age: int
    patient_income: float
    claim_type: str
    provider_specialty: str
    cluster: int = 0
    submission_method: str = "Online"
    diagnosis_codes: List[str] = Field(default_factory=list)
    procedure_codes: List[str] = Field(default_factory=list)
```

### Response Schema: `AgentResponse`
```python
class AgentResponse(BaseModel):
    prediction: str                      # "Fraud" | "Legitimate" | "Suspect"
    fraud_score: float                   # Range [0.05, 0.96]
    model_name: str                      # "Approach3-RuleAgentChain"
    feature_count: int                   # 6 evaluated rules
    agent_id: str                        # "agent-chain-<audit_id>"
    audit_trail: List[AuditStep]         # Detailed per-agent trace
    execution_time_ms: float             # Total pipeline latency
    requires_human_review: bool          # Flag for SIU triage
    review_route: str                    # "APPROVED" | "FLAGGED_FOR_INVESTIGATION" | "ESCALATED_TO_SIU"
```

---

## 5. Cohort Evaluation Metrics & Benchmark Performance

Empirical validation stored in `evaluation/agentic_cohort_metrics.json`:

1. **Indian Synthetic Benchmark Cohort (`n=50`, `25` Legit / `25` Fraud, 50 itemized PDF hospital bills):**
   - Accuracy: `1.000` (100.0%)
   - Precision: `1.000` (100.0%)
   - Recall: `1.000` (100.0%)
   - F1-Score: `1.000` (1.000)
   - Confusion Matrix: `[[25, 0], [0, 25]]` (0 false positives, 0 false negatives)
   - Mean Pipeline Latency: `0.107 ms`
   - Tier-2 Adjudication Triage: `APPROVED = 21`, `FLAGGED_FOR_INVESTIGATION = 6`, `ESCALATED_TO_SIU = 23`.

2. **Core Mock Evaluation Cohort (`n=100`, `50` Legit / `50` Fraud, 100 itemized PDF bills):**
   - Accuracy: `1.000` (100.0%)
   - Confusion Matrix: `[[50, 0], [0, 50]]`
   - Tier-2 Adjudication Triage: `APPROVED = 37`, `FLAGGED_FOR_INVESTIGATION = 14`, `ESCALATED_TO_SIU = 49`.

3. **High-Resolution Multi-Panel Visualization:**
   - `evaluation/approach3_cohort_summary.png` (`180,474` B, `3660x1440` RGBA): Displays fraud score separation, rule activation histograms, and triage distributions.

---

**Navigation:** [← 03 Approach 2 DL](03_APPROACH_2_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [05 Backend Gateway →](05_BACKEND_FILES.md)
