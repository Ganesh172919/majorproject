from datetime import datetime, timezone
import time
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import List, Dict, Any, Optional, Union
from ..services.xai_service import explainer, log_audit
from ..money import format_model_money

router = APIRouter(prefix="/predict", tags=["predict"])


class ClaimInput(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, allow_inf_nan=False)

    claim_amount: float = Field(..., ge=0, description="Claim amount in frozen model units; the gateway accepts INR")
    patient_age: int = Field(..., ge=0, le=120, description="Patient age in years")
    patient_income: float = Field(..., ge=0, description="Annual income in frozen model units; the gateway accepts INR")
    claim_type: str = Field(..., description="Type of medical claim")
    provider_specialty: str = Field(..., description="Healthcare provider specialty")
    cluster: Optional[int] = Field(default=None, description="Optional cohort cluster metadata")
    submission_method: str = Field(..., description="Claim submission method")
    diagnosis_codes: Optional[List[str]] = Field(None, description="ICD-10 diagnosis codes")
    procedure_codes: Optional[List[str]] = Field(None, description="Procedure codes")
    claim_date: Optional[str] = Field(None, description="Optional YYYY-MM-DD intake date")

    @model_validator(mode="before")
    @classmethod
    def _normalize_pascal_case_aliases(cls, data: Any) -> Any:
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

        for single_key, list_key in (
            ("DiagnosisCode", "diagnosis_codes"),
            ("DiagnosisCodes", "diagnosis_codes"),
            ("ProcedureCode", "procedure_codes"),
            ("ProcedureCodes", "procedure_codes"),
        ):
            if list_key not in normalized and single_key in normalized and normalized[single_key] is not None:
                val: Union[str, List[str]] = normalized[single_key]
                normalized[list_key] = val if isinstance(val, list) else [str(val)]
        return normalized


class AgentResponse(BaseModel):
    prediction: str
    fraud_score: float
    model_name: str
    feature_count: int
    agent_id: str
    audit_trail: List[Dict[str, Any]]


def _evaluate_clinical_rules(input_data: ClaimInput) -> tuple[float, List[Dict[str, Any]]]:
    findings: List[Dict[str, Any]] = []
    income = max(float(input_data.patient_income), 1.0)
    amount = float(input_data.claim_amount)
    ratio_pct = (amount / income) * 100.0
    high_hits = 0
    med_hits = 0

    if ratio_pct >= 20.0:
        high_hits += 1
        findings.append({"rule": "INCOME_RATIO_EXTREME", "severity": "HIGH", "detail": f"Claim equals {ratio_pct:.1f}% of annual income (>=20%)."})
    elif ratio_pct >= 12.5:
        med_hits += 1
        findings.append({"rule": "INCOME_RATIO_ELEVATED", "severity": "MEDIUM", "detail": f"Claim equals {ratio_pct:.1f}% of annual income (12.5%-20%)."})

    if input_data.provider_specialty == "Pediatrics" and input_data.patient_age >= 19:
        high_hits += 1
        findings.append({"rule": "SPECIALTY_AGE_MISMATCH", "severity": "HIGH", "detail": f"Pediatrics specialty billed for adult patient (age {input_data.patient_age})."})

    if input_data.claim_type == "Routine" and amount >= 6500.0:
        high_hits += 1
        findings.append({"rule": "ROUTINE_BILLING_SPIKE", "severity": "HIGH", "params": {"amount_units": amount, "threshold_units": 6500}, "detail": f"Routine claim amount {format_model_money(amount)} meets or exceeds the {format_model_money(6500)} study threshold."})

    if input_data.claim_type == "Emergency" and amount < 200.0:
        med_hits += 1
        findings.append({"rule": "EMERGENCY_UNDER_BILLING", "severity": "MEDIUM", "params": {"amount_units": amount, "threshold_units": 200}, "detail": f"Emergency claim amount {format_model_money(amount)} is below the {format_model_money(200)} study threshold."})

    if income <= 53000.0 and amount >= 6000.0:
        high_hits += 1
        findings.append({"rule": "HIGH_VALUE_LOW_INCOME", "severity": "HIGH", "params": {"amount_units": amount, "income_units": input_data.patient_income, "threshold_units": 6000, "income_threshold_units": 53000}, "detail": f"Claim at least {format_model_money(6000)} with annual income at most {format_model_money(53000)} triggers a study screening rule."})

    if input_data.submission_method == "Paper" and amount >= 8000.0:
        med_hits += 1
        findings.append({"rule": "MANUAL_PAPER_HIGH_VALUE", "severity": "MEDIUM", "params": {"amount_units": amount, "threshold_units": 8000}, "detail": f"Paper submission at least {format_model_money(8000)} requires source-document review under the study rule."})

    score = min(0.05 + high_hits * 0.28 + med_hits * 0.14, 0.96)
    return round(score, 4), findings


KNOWN_SPECIALTIES = {"Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"}
KNOWN_CLAIM_TYPES = {"Emergency", "Inpatient", "Outpatient", "Routine"}
KNOWN_METHODS = {"Online", "Paper", "Phone"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@router.post("", response_model=AgentResponse, include_in_schema=False)
@router.post("/", response_model=AgentResponse)
async def predict_fraud(input_data: ClaimInput):
    """Six-agent chain: ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit.

    Each agent records its own start time and latency so the dashboard can show
    a real execution log rather than a static diagram.
    """
    trail: List[Dict[str, Any]] = []

    def step(agent: str, started: float, started_at: str, **payload: Any) -> None:
        trail.append({"agent": agent, "status": payload.pop("status", "completed"), "timestamp": started_at,
                      "latency_ms": round((time.perf_counter() - started) * 1000.0, 3), **payload})

    # 1. Ingestion: normalise the record the other agents read.
    t0, ts = time.perf_counter(), _now()
    features = {
        "claim_amount": float(input_data.claim_amount),
        "patient_age": int(input_data.patient_age),
        "patient_income": float(input_data.patient_income),
        "claim_type": input_data.claim_type,
        "provider_specialty": input_data.provider_specialty,
        "submission_method": input_data.submission_method,
    }
    step("ingestion", t0, ts, details={"fields_used": list(features), "submission_method": input_data.submission_method})

    # 2. Validation: flag vocabulary the rules were not designed for.
    t0, ts = time.perf_counter(), _now()
    warnings = []
    if input_data.provider_specialty not in KNOWN_SPECIALTIES:
        warnings.append(f"Unknown specialty '{input_data.provider_specialty}'")
    if input_data.claim_type not in KNOWN_CLAIM_TYPES:
        warnings.append(f"Unknown claim type '{input_data.claim_type}'")
    if input_data.submission_method not in KNOWN_METHODS:
        warnings.append(f"Unknown submission method '{input_data.submission_method}'")
    if input_data.patient_income <= 0:
        warnings.append("Income is zero; the income-ratio rule uses a floor of 1")
    step("validation", t0, ts, status="completed_with_warnings" if warnings else "completed",
         details={"warnings": warnings, "diagnosis_codes": input_data.diagnosis_codes or [],
                  "procedure_codes": input_data.procedure_codes or []})

    # 3. Risk scorer: transparent additive rulebook.
    t0, ts = time.perf_counter(), _now()
    fraud_score, findings = _evaluate_clinical_rules(input_data)
    step("risk-scorer", t0, ts, score=fraud_score, details={"rules_triggered": findings})

    # 4. XAI explainer: exact per-rule and per-field contributions.
    t0, ts = time.perf_counter(), _now()
    xai_payload = explainer.explain_prediction(features, findings)
    step("xai-explainer", t0, ts, features=xai_payload["feature_importances"],
         details={"method": xai_payload["method"], "rule_contributions": xai_payload["rule_contributions"],
                  "base_score": xai_payload["base_score"]})

    # 5. Decision policy: 0.5 threshold plus a human-review route.
    t0, ts = time.perf_counter(), _now()
    prediction = "Fraud" if fraud_score >= 0.5 else "Legitimate"
    high = sum(1 for f in findings if f["severity"] == "HIGH")
    route = "ESCALATE_TO_SIU" if fraud_score >= 0.75 else ("MANUAL_REVIEW" if findings else "ROUTINE_REVIEW")
    step("decision-policy", t0, ts, details={"verdict": prediction, "threshold": 0.5, "high_hits": high,
                                             "medium_hits": len(findings) - high, "review_route": route})

    # 6. Audit: chain-of-custody id (bounded in-memory log).
    t0, ts = time.perf_counter(), _now()
    audit_id = log_audit("risk-scorer", "completed", {"score": fraud_score, "findings": len(findings), "route": route})
    step("audit", t0, ts, details={"audit_id": audit_id, "requires_human_review": True})

    return AgentResponse(
        prediction=prediction,
        fraud_score=fraud_score,
        model_name="Approach3-RuleAgentChain",
        feature_count=len(features),
        agent_id=f"agent-chain-{audit_id}",
        audit_trail=trail,
    )
