"""Explanations and audit log for the Approach 3 rule-agent chain.

The risk scorer is additive: ``score = 0.05 + 0.28 * HIGH + 0.14 * MEDIUM``
(capped at 0.96). Because the score is a sum, each triggered rule's share of
the score is known exactly, so the explanation below is an exact attribution
for this scorer rather than an approximation. Each rule's contribution is split
evenly across the input fields that the rule reads.
"""
from collections import deque
from typing import Any, Deque, Dict, List, Optional
import hashlib
import time

BASE_SCORE = 0.05
SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}
SCORE_CAP = 0.96

# Which claim fields each rule looks at.
RULE_FEATURES = {
    "INCOME_RATIO_EXTREME": ("claim_amount", "patient_income"),
    "INCOME_RATIO_ELEVATED": ("claim_amount", "patient_income"),
    "SPECIALTY_AGE_MISMATCH": ("provider_specialty", "patient_age"),
    "ROUTINE_BILLING_SPIKE": ("claim_type", "claim_amount"),
    "EMERGENCY_UNDER_BILLING": ("claim_type", "claim_amount"),
    "HIGH_VALUE_LOW_INCOME": ("claim_amount", "patient_income"),
    "MANUAL_PAPER_HIGH_VALUE": ("submission_method", "claim_amount"),
}


class XAIExplainer:
    """Exact additive attribution of the rule-based fraud score."""

    def explain_prediction(self, input_data: Dict[str, Any],
                           findings: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        findings = findings or []
        raw = BASE_SCORE + sum(SEVERITY_WEIGHT.get(f.get("severity", ""), 0.0) for f in findings)
        # If the cap bites, scale every rule's contribution by the same factor
        # so the parts still add up to the reported score.
        scale = (SCORE_CAP - BASE_SCORE) / (raw - BASE_SCORE) if raw > SCORE_CAP else 1.0
        rule_contributions = []
        per_feature = {key: 0.0 for key in input_data}
        for finding in findings:
            weight = SEVERITY_WEIGHT.get(finding.get("severity", ""), 0.0) * scale
            fields = RULE_FEATURES.get(finding.get("rule", ""), ())
            rule_contributions.append({"rule": finding.get("rule"), "severity": finding.get("severity"),
                                       "contribution": round(weight, 4), "features": list(fields)})
            for name in fields:
                per_feature[name] = per_feature.get(name, 0.0) + weight / max(len(fields), 1)
        features = {key: {"value": input_data.get(key), "impact": round(per_feature.get(key, 0.0), 4)}
                    for key in input_data}
        return {
            "feature_importances": features,
            "rule_contributions": rule_contributions,
            "base_score": BASE_SCORE,
            "score": round(min(raw, SCORE_CAP), 4),
            "method": "exact additive rule attribution",
        }


# Bounded in-memory audit log: a long-running service must not grow without limit.
audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)
explainer = XAIExplainer()


def log_audit(agent: str, status: str, details: Optional[Dict[str, Any]] = None) -> str:
    entry = {
        "agent": agent,
        "status": status,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "details": details or {},
    }
    entry["id"] = hashlib.sha256(
        f"{agent}{time.time_ns()}{details}".encode()
    ).hexdigest()[:12]
    audit_log.append(entry)
    return entry["id"]


def get_audit_trail() -> List[Dict[str, Any]]:
    return list(audit_log)
