# Approach 3: Agentic AI Investigation & Forensic Audit — Technical Documentation

> **Domain:** Multi-Agent Clinical Adjudication, Deterministic Rules & Chain-of-Custody XAI  
> **Lead Developer:** B. Varshith (`23BDS011`) · **Team:** J. Ganesh (`23BDS024`), M. Jagadeshwar (`23BDS033`)  
> **Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`), Department of DSAI, IIIT Dharwad  

---

## 1. Dual Deployment Architecture

Approach 3 operates both as a standalone REST microservice (`Approach-3-Agentic-AI/`) and as the 7-tool forensic orchestrator embedded directly in the unified platform (`Approch-1/src/agentic_engine.py`):

1. **Standalone FastAPI Service (`Approach-3-Agentic-AI/app/main.py`, default port `8020`):**
   - Exposes `GET /health` (`{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}` in `v0.2.0`) and `POST /agentic/predict` (as well as `/agentic/predict/` without 307 redirect).
   - **Host Binding, CORS & Validation Hardening (`v0.2.0`):** [`run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) (`11` lines) reads `AGENTIC_HOST` (default `"127.0.0.1"`) and `AGENTIC_PORT` (default `"8020"`), logging `"A bounded audit log (last 500 entries) is kept for agent actions"`. [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (`35` lines, `version="0.2.0"`) enforces restricted CORS (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`) and a non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`).
   - **Backward-Compatible Dual-Schema Validation:** `ClaimInput` accepts both snake_case gateway payloads (`claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`, `diagnosis_codes`, `procedure_codes`) and canonical Excel/`ml-service` PascalCase payloads (`ClaimAmount`, `PatientAge`, `PatientIncome`, `ClaimType`, `ProviderSpecialty`, `Cluster`, `ClaimSubmissionMethod`, `DiagnosisCode`, `ProcedureCode`).
   - Executes four deterministic stages (`ingestion` -> `validation` -> `risk-scorer` -> `xai-explainer`) — expanded in `v0.2.0` (`app/api/predict.py`, `188` lines) to the **6-agent chain** (`ingestion` -> `validation` -> `risk-scorer` -> `xai-explainer` -> `decision-policy` -> `audit`) with per-step `latency_ms` (`time.perf_counter()`), `completed_with_warnings` validation checks (`KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, `patient_income <= 0`), `decision-policy` routing (`review_route`: `ESCALATE_TO_SIU`, `MANUAL_REVIEW`, `ROUTINE_REVIEW`), `audit` flag (`requires_human_review: True`), and response fields `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`, backed by `XAIExplainer` (`BASE_SCORE=0.05`, `SEVERITY_WEIGHT`, `SCORE_CAP=0.96`, `RULE_FEATURES`, proportional cap `scale`, `method="exact additive rule attribution"`) and `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` (`time.time_ns()` 12-char SHA-256 `id`) in `app/services/xai_service.py` (`80` lines).

2. **Unified 7-Tool Agentic Orchestrator (`Approch-1/src/agentic_engine.py` -> `run_agentic_investigation`):**
   - Orchestrates 7 specialized tools per claim:
     1. `get_claim_details` (intake normalization & billing/income ratio extraction)
     2. `run_ml_predictions` (29-feature baseline + cluster-free 28-feature intake consensus)
     3. `run_dl_predictions` (PyTorch supervised suite + uncalibrated Autoencoder MSE check)
     4. `run_fraud_rules` (deterministic clinical & billing policy rulebook)
     5. `find_similar_claims` (4,500-claim empirical cosine K-NN lookup, `k=5`)
     6. `compare_models` (cross-model consensus & disagreement spread check)
     7. `get_explanations` (weighted evidence fusion: `0.30*Intake_ML + 0.25*Baseline_ML + 0.20*DL + 0.15*Rules + 0.10*KNN`)

---

## 2. Deterministic Clinical & Policy Rulebook

Both the standalone endpoint and the unified orchestrator enforce interpretable clinical thresholds:
- **Income Burden (`>=20.0%` HIGH / `12.5%-20.0%` MEDIUM):** Flags catastrophic or elevated claim-to-income ratios (`Fraud` empirical mean `24.0%` vs `Legitimate` `5.5%`).
- **Age-Specialty Concordance (`Pediatrics` with `age >= 19` HIGH):** Detects adult patient billing routed through pediatric specialty codes.
- **Routine Encounter Upcoding (`Routine` with `amount >= $6,500` HIGH):** Flags preventive/routine encounters billed at inpatient surgical levels.
- **Emergency Under-Billing (`Emergency` with `amount < $200` MEDIUM):** Flags anomalous triage claims.
- **Low-Income High-Value Billing (`income <= $53,000` & `amount >= $6,000` HIGH):** Captures financial distress mismatches.
- **Manual Paper High-Value Bypass (`Paper` submission & `amount >= $8,000` MEDIUM):** Flags high-dollar paper claims bypassing real-time electronic edits.

---

## 3. Cohort Evaluation Summary

See [`../evaluation/README.md`](../evaluation/README.md) and [`../evaluation/agentic_cohort_metrics.json`](../evaluation/agentic_cohort_metrics.json) for full verified results across the **50-claim Indian Synthetic Benchmark** (`F1 = 1.0000`, `0.107 ms` avg audit latency, `21 APPROVED / 6 FLAGGED_FOR_INVESTIGATION / 23 ESCALATED_TO_SIU` in Decision Triage), the **100-claim Mock Cohort** (`F1 = 1.0000` via 7-tool orchestrator, `37 / 14 / 49` Decision Triage spread), and live OpenRouter/Groq Tier-2 LLM escalation.
