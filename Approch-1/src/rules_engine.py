"""Declarative, versioned fraud-screening rules with backtesting.

The ruleset lives in ``Approch-1/knowledge/rules/fraud_rules_v1.json`` so a
reviewer can read, version and audit it without reading Python. Conditions use
a small JSON grammar (``all``/``any``/``not`` plus ``eq``, ``ne``, ``in``,
``gt``, ``gte``, ``lt``, ``lte`` and half-open ``between``). The claim-scope
rules and their scoring are identical to Agent K's
``run_deterministic_fraud_rules``, which keeps the two paths comparable.
Every rule carries the policy clauses (``policy_refs``) that justify it; the
explanations cite those clauses.
"""
from __future__ import annotations

import datetime as _dt
import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import numpy as np

KNOWLEDGE_DIR = Path(__file__).resolve().parents[1] / "knowledge"
RULESET_PATH = KNOWLEDGE_DIR / "rules" / "fraud_rules_v1.json"
OPERATORS = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "in": lambda a, b: a in b,
    "gt": lambda a, b: a is not None and a > b,
    "gte": lambda a, b: a is not None and a >= b,
    "lt": lambda a, b: a is not None and a < b,
    "lte": lambda a, b: a is not None and a <= b,
    "between": lambda a, b: a is not None and b[0] <= a < b[1],
}


@lru_cache(maxsize=1)
def load_ruleset() -> Dict[str, Any]:
    ruleset = json.loads(RULESET_PATH.read_text(encoding="utf-8"))
    ids = [rule["id"] for rule in ruleset["rules"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate rule ids in ruleset")
    for rule in ruleset["rules"]:
        _validate_condition(rule["when"], rule["id"])
    return ruleset


def _validate_condition(node: Dict[str, Any], rule_id: str) -> None:
    if "all" in node or "any" in node:
        for child in node.get("all", node.get("any", [])):
            _validate_condition(child, rule_id)
    elif "not" in node:
        _validate_condition(node["not"], rule_id)
    elif node.get("op") not in OPERATORS or "field" not in node:
        raise ValueError(f"Rule {rule_id}: invalid condition {node}")


def _number(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
        return number if np.isfinite(number) else default
    except (TypeError, ValueError):
        return default


def derive_facts(claim: Dict[str, Any], document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Claim fields plus derived fields the rules refer to."""
    facts = dict(claim)
    amount = _number(claim.get("ClaimAmount"))
    income = max(_number(claim.get("PatientIncome"), 50000.0), 1.0)
    facts["ClaimAmount"] = amount
    facts["PatientIncome"] = _number(claim.get("PatientIncome"), 50000.0)
    facts["PatientAge"] = int(_number(claim.get("PatientAge"), 45))
    facts["amount_income_ratio"] = amount / income
    try:
        day = _dt.date.fromisoformat(str(claim.get("ClaimDate", ""))[:10])
    except ValueError:
        day = _dt.date(2024, 3, 15)
    facts["is_weekend"] = day.weekday() >= 5
    if document:
        facts.update({key: value for key, value in document.items() if key.startswith("doc_")})
    return facts


def _matches(node: Dict[str, Any], facts: Dict[str, Any]) -> bool:
    if "all" in node:
        return all(_matches(child, facts) for child in node["all"])
    if "any" in node:
        return any(_matches(child, facts) for child in node["any"])
    if "not" in node:
        return not _matches(node["not"], facts)
    if node["field"] not in facts:
        return False
    try:
        return bool(OPERATORS[node["op"]](facts[node["field"]], node["value"]))
    except TypeError:
        return False


def _render(template: str, facts: Dict[str, Any]) -> str:
    view = {key: value for key, value in facts.items()}
    view["amount_income_ratio_pct"] = f"{facts.get('amount_income_ratio', 0) * 100:.1f}%"
    view["ClaimAmount_fmt"] = f"{facts.get('ClaimAmount', 0):,.2f}"
    view["PatientIncome_fmt"] = f"{facts.get('PatientIncome', 0):,.2f}"
    if "doc_amount_difference_ratio" in facts:
        view["doc_amount_difference_pct"] = f"{facts['doc_amount_difference_ratio'] * 100:.1f}%"
    try:
        return template.format(**view)
    except (KeyError, ValueError):
        return template


def evaluate_rules(claim: Dict[str, Any], document: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Run the ruleset. Document rules run only when document facts are supplied."""
    ruleset = load_ruleset()
    facts = derive_facts(claim, document)
    fired: List[Dict[str, Any]] = []
    fired_ids: set[str] = set()
    passed: List[str] = []
    for rule in ruleset["rules"]:
        if rule["scope"] == "document" and not document:
            continue
        if any(blocker in fired_ids for blocker in rule.get("unless", [])):
            passed.append(rule["id"])
            continue
        if _matches(rule["when"], facts):
            fired_ids.add(rule["id"])
            fired.append({
                "id": rule["id"], "code": rule["code"], "typology": rule["typology"], "severity": rule["severity"],
                "scope": rule["scope"], "reason_code": rule["reason_code"],
                "detail": _render(rule["message"], facts), "action": rule["action"], "policy_refs": rule["policy_refs"],
            })
        else:
            passed.append(rule["id"])
    scoring = ruleset["scoring"]
    claim_rules = [rule for rule in fired if rule["scope"] == "claim"]
    high = sum(rule["severity"] == "HIGH" for rule in claim_rules)
    medium = sum(rule["severity"] == "MEDIUM" for rule in claim_rules)
    score = min(scoring["base"] + scoring["high_weight"] * high + scoring["medium_weight"] * medium, scoring["cap"])
    return {
        "ruleset": ruleset["ruleset"], "version": ruleset["version"],
        "fired": fired, "passed": passed, "fired_count": len(fired),
        "high_count": sum(rule["severity"] == "HIGH" for rule in fired),
        "rule_risk_pct": round(score * 100.0, 1),
        "derived": {"amount_income_ratio": round(facts["amount_income_ratio"], 4), "is_weekend": facts["is_weekend"]},
    }


def backtest(frame, labels: Iterable[int]) -> Dict[str, Any]:
    """Per-rule hit rate, precision, recall and lift over a labelled frame."""
    y = np.asarray(list(labels), dtype=int)
    records = frame.to_dict(orient="records")
    hits = {rule["id"]: np.zeros(len(records), dtype=bool) for rule in load_ruleset()["rules"] if rule["scope"] == "claim"}
    scores = np.zeros(len(records))
    for index, row in enumerate(records):
        row = {**row, "ClaimDate": str(row.get("ClaimDate", ""))[:10]}
        result = evaluate_rules(row)
        scores[index] = result["rule_risk_pct"] / 100.0
        for rule in result["fired"]:
            hits[rule["id"]][index] = True
    prevalence = float(y.mean()) if len(y) else 0.0
    rows = []
    by_id = {rule["id"]: rule for rule in load_ruleset()["rules"]}
    for rule_id, mask in hits.items():
        tp = int((mask & (y == 1)).sum())
        precision = tp / int(mask.sum()) if mask.sum() else None
        rows.append({
            "id": rule_id, "code": by_id[rule_id]["code"], "severity": by_id[rule_id]["severity"],
            "hits": int(mask.sum()), "hit_rate": float(mask.mean()), "true_positives": tp,
            "precision": precision, "recall": tp / int(y.sum()) if y.sum() else None,
            "lift": (precision / prevalence) if precision is not None and prevalence else None,
        })
    flagged = scores >= 0.5
    tp = int((flagged & (y == 1)).sum())
    return {
        "claims": int(len(y)), "fraud_labels": int(y.sum()), "prevalence": prevalence, "rules": rows,
        "combined_score_at_50": {
            "flagged": int(flagged.sum()), "precision": tp / int(flagged.sum()) if flagged.sum() else None,
            "recall": tp / int(y.sum()) if y.sum() else None,
        },
    }
