"""Claim Intelligence: one explainable, risk-controlled assessment of a claim.

Combines the pieces a claims-operations team expects from a modern fraud
platform, using only validated artifacts:

* the cluster-free 28-feature XGBoost checkpoint (``submission/models/intake``);
* calibration, conformal quantiles and the F1 threshold fitted on the
  validation split by ``submission/scripts/research_audit.py``;
* exact TreeSHAP attributions (XGBoost ``pred_contribs``) summed per intake field;
* example-dependent cost: review when p x ClaimAmount >= investigation cost;
* class-conditional split-conformal prediction sets (ambiguous -> human);
* nearest counterfactuals on ClaimAmount and PatientIncome (Wachter et al., 2017);
* the declarative rules engine and cited policy clauses (hybrid BM25/TF-IDF RAG);
* a reviewer explanation and a member letter that cite clause ids.

The output is a recommendation for a human reviewer, never an automatic denial
(POL-9.1).
"""
from __future__ import annotations

import json
import os
import time
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import requests
from xgboost import DMatrix

from .agentic_engine import build_intake_frame, get_intake_resources, get_intake_thresholds
from .config import GEMINI_BASE_URL, GEMINI_KEY_POOL, GEMINI_MODEL
from .logger import get_logger
from .policy_rag import evidence_for_claim, verify_citations
from .rules_engine import evaluate_rules

logger = get_logger("approach1.claim_intelligence")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AUDIT_PATH = PROJECT_ROOT / "submission" / "results" / "research_audit.json"
CATEGORICAL = ["PatientGender", "ProviderSpecialty", "PatientMaritalStatus", "PatientEmploymentStatus",
               "ClaimType", "ClaimSubmissionMethod"]
FIELD_LABELS = {
    "ClaimAmount": "Claim amount", "PatientIncome": "Declared income", "PatientAge": "Member age",
    "ClaimYear": "Claim year", "ClaimMonth": "Claim month", "ClaimDayOfWeek": "Day of week",
    "PatientGender": "Gender", "ProviderSpecialty": "Provider specialty", "PatientMaritalStatus": "Marital status",
    "PatientEmploymentStatus": "Employment status", "ClaimType": "Claim type", "ClaimSubmissionMethod": "Submission channel",
}
SLA_HOURS = {"P1": 24, "P2": 72, "P3": 120, "P4": 240}
REASON_TEXT = {
    "RC-01": "The claimed amount is large compared with the declared annual income.",
    "RC-02": "The pediatric benefit was used for an adult member.",
    "RC-03": "The routine visit is above the routine-care sub-limit.",
    "RC-04": "High-cost treatment needs a pre-authorisation reference.",
    "RC-05": "Small emergency charges may belong to one encounter.",
    "RC-06": "A high-value paper claim needs confirmation from the provider.",
    "RC-07": "A routine service dated on a weekend needs appointment confirmation.",
    "RC-08": "The claim and the bill do not agree.",
    "RC-09": "The same document appears on another claim.",
    "RC-10": "The document shows signs of editing.",
    "RC-11": "The screening model referred the claim for review.",
    "RC-12": "The evidence was incomplete or uncertain.",
}
DOCUMENTS_BY_REASON = {
    "RC-01": "proof of income and your confirmation of the services received",
    "RC-02": "the provider's specialty registration and the member's identity document",
    "RC-03": "the itemized bill with procedure codes and the visit notes",
    "RC-04": "the pre-authorisation reference or the discharge summary",
    "RC-05": "all bills for the emergency visit on that date",
    "RC-06": "the original paper bill",
    "RC-07": "the appointment record for the visit",
    "RC-08": "the original itemized bill",
    "RC-09": "the original receipt from the provider",
    "RC-10": "an original or certified copy of the bill",
}


@lru_cache(maxsize=1)
def serving_config() -> Dict[str, Any]:
    """Validation-fitted serving parameters; falls back to metrics.csv thresholds."""
    cost = float(os.getenv("INVESTIGATION_COST_UNITS", "150"))
    config: Dict[str, Any] = {"source": "defaults", "investigation_cost": cost, "calibration_served": "raw",
                              "isotonic": None, "conformal": None,
                              "f1_threshold": float(get_intake_thresholds().get("XGBoost", 0.5)),
                              "shortcut": None}
    try:
        audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        serving = audit["serving"]
        config.update(source=f"{audit['script']} ({audit['generated_utc']})",
                      calibration_served=serving.get("calibration_served", "raw"),
                      isotonic=serving.get("isotonic"), conformal=serving.get("conformal"),
                      f1_threshold=float(serving.get("f1_threshold", config["f1_threshold"])),
                      shortcut=audit.get("shortcut_audit", {}).get("finding"))
        if "INVESTIGATION_COST_UNITS" not in os.environ:
            config["investigation_cost"] = float(serving.get("investigation_cost", cost))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        logger.warning("Research audit serving parameters unavailable (%s); using defaults", exc)
    return config


def _calibrate(raw: np.ndarray, config: Dict[str, Any]) -> np.ndarray:
    iso = config.get("isotonic")
    if config.get("calibration_served") == "isotonic" and iso and iso.get("x"):
        return np.interp(raw, iso["x"], iso["y"])
    return raw


def conformal_set(p: float, config: Dict[str, Any]) -> Dict[str, Any]:
    conformal = config.get("conformal") or {}
    q = conformal.get("quantiles")
    if not q:
        return {"available": False, "labels": [], "alpha": None}
    fraud = (1.0 - p) <= q["1"]
    legit = p <= q["0"]
    filled = not (fraud or legit)
    if filled:
        fraud, legit = p >= 0.5, p < 0.5
    labels = [name for name, keep in (("Legitimate", legit), ("Fraud", fraud)) if keep]
    return {"available": True, "alpha": conformal.get("alpha"), "coverage_target": 1 - float(conformal.get("alpha", 0.1)),
            "coverage_guarantee": False,
            "limitation": "Empirical diagnostic on reused validation data; no independent-calibration or external coverage guarantee.",
            "labels": labels, "ambiguous": len(labels) == 2, "filled_from_argmax": filled, "quantiles": q}


def _field_of(feature: str) -> str:
    name = feature.split("__", 1)[-1]
    return next((field for field in CATEGORICAL if name.startswith(field + "_")), name)


def treeshap(model, features: np.ndarray, names: List[str], claim: Dict[str, Any]) -> Dict[str, Any]:
    contribs = model.get_booster().predict(DMatrix(features), pred_contribs=True)[0]
    margin = float(model.get_booster().predict(DMatrix(features), output_margin=True)[0])
    per_field: Dict[str, float] = {}
    for j, name in enumerate(names):
        field = _field_of(name)
        per_field[field] = per_field.get(field, 0.0) + float(contribs[j])
    base = float(contribs[-1])
    rows = []
    for field, value in sorted(per_field.items(), key=lambda item: -abs(item[1])):
        raw = claim.get(field)
        if field in ("ClaimYear", "ClaimMonth", "ClaimDayOfWeek"):
            raw = build_intake_frame(claim).iloc[0][field]
        shown = f"{raw:,.2f}" if isinstance(raw, float) else str(raw)
        rows.append({"field": field, "label": FIELD_LABELS.get(field, field), "value": shown,
                     "log_odds": round(value, 4), "direction": "raises" if value > 0 else "lowers" if value < 0 else "neutral"})
    return {"method": "exact TreeSHAP (XGBoost pred_contribs), log-odds, one-hot columns summed per field",
            "base_log_odds": round(base, 4), "margin_log_odds": round(margin, 4),
            "additivity_error": round(abs(base + sum(per_field.values()) - margin), 8), "fields": rows}


def counterfactuals(model, prep, claim: Dict[str, Any], threshold: float, config: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Smallest single-field change on ClaimAmount or PatientIncome that crosses the threshold."""
    out = []
    base = build_intake_frame(claim)
    current = float(_calibrate(model.predict_proba(prep.transform(base))[:, 1], config)[0])
    flagged = current >= threshold
    for field, upper in (("ClaimAmount", max(20000.0, 2.0 * float(base.iloc[0]["ClaimAmount"]))),
                         ("PatientIncome", max(160000.0, 2.0 * float(base.iloc[0]["PatientIncome"])))):
        grid = np.linspace(0.0, upper, 401)
        frame = base.loc[base.index.repeat(len(grid))].reset_index(drop=True)
        frame[field] = grid
        probs = _calibrate(model.predict_proba(prep.transform(frame))[:, 1], config)
        crossing = (probs < threshold) if flagged else (probs >= threshold)
        if not crossing.any():
            out.append({"field": field, "label": FIELD_LABELS[field], "found": False,
                        "detail": f"No value between 0 and {upper:,.0f} changes the screening outcome."})
            continue
        original = float(base.iloc[0][field])
        index = int(np.argmin(np.where(crossing, np.abs(grid - original), np.inf)))
        out.append({"field": field, "label": FIELD_LABELS[field], "found": True, "value": round(float(grid[index]), 2),
                    "probability_at_value": round(float(probs[index]), 4),
                    "detail": f"With {FIELD_LABELS[field].lower()} {grid[index]:,.0f} instead of {original:,.0f} "
                              f"the model would {'not ' if flagged else ''}refer the claim (p = {probs[index]:.3f})."})
    return out


def _route(p: float, threshold: float, expected_loss: float, cost: float, conformal: Dict[str, Any],
           rules: Dict[str, Any]) -> Dict[str, Any]:
    claim_high = [r for r in rules["fired"] if r["scope"] == "claim" and r["severity"] == "HIGH"]
    doc_rules = [r for r in rules["fired"] if r["scope"] == "document"]
    duplicate = any(r["id"] == "D02" for r in doc_rules)
    reasons = []
    if duplicate or (p >= 0.80 and claim_high) or (p >= 0.5 and any(r["severity"] == "HIGH" for r in doc_rules)):
        route = "ESCALATE_TO_SIU"
        reasons.append("High calibrated score with a high-severity indicator, or a duplicate/altered document (SOP-1.2).")
    else:
        if conformal.get("ambiguous"):
            reasons.append("The conformal prediction set contains both labels.")
        if expected_loss >= cost:
            reasons.append(f"Expected loss {expected_loss:,.2f} is at least the review cost {cost:,.0f}.")
        if claim_high:
            reasons.append(f"{len(claim_high)} high-severity rule(s) fired.")
        if doc_rules:
            reasons.append(f"{len(doc_rules)} document check(s) failed.")
        if p >= threshold:
            reasons.append(f"Score {p:.3f} is at or above the validation F1 threshold {threshold:.3f}.")
        route = "MANUAL_REVIEW" if reasons else "ROUTINE_REVIEW"
        if not reasons:
            reasons.append("Low expected loss, a single-label conformal set and no high-severity indicator.")
    if route == "ESCALATE_TO_SIU" or expected_loss >= 5000:
        priority = "P1"
    elif expected_loss >= 1500 or (route == "MANUAL_REVIEW" and claim_high):
        priority = "P2"
    elif route == "MANUAL_REVIEW":
        priority = "P3"
    else:
        priority = "P4"
    return {"route": route, "priority": priority, "sla_hours": SLA_HOURS[priority], "reasons": reasons,
            "policy_basis": ["SOP-1.2", "SOP-2.1"]}


def _reason_codes(p: float, threshold: float, conformal: Dict[str, Any], rules: Dict[str, Any]) -> List[str]:
    codes = list(dict.fromkeys(rule["reason_code"] for rule in rules["fired"] if rule["severity"] != "LOW"))
    if p >= threshold:
        codes.append("RC-11")
    if conformal.get("ambiguous"):
        codes.append("RC-12")
    return codes


def _templates(claim, p, raw, threshold, cost, expected_loss, conformal, shap, cfs, rules, evidence, route, codes, config):
    top = [f for f in shap["fields"] if f["direction"] != "neutral"][:4]
    drivers = "; ".join(f"{f['label']} {f['value']} {f['direction']} the score ({f['log_odds']:+.2f} log-odds)" for f in top)
    cited = {c["chunk_id"] for c in evidence["clauses"]}
    reviewer = [
        f"Route: {route['route'].replace('_', ' ').lower()}, priority {route['priority']} "
        f"(first action within {route['sla_hours']} h) [SOP-1.2] [SOP-2.1].",
        f"Model: intake XGBoost (28 fields, no Cluster). Score {p:.3f} ({config['calibration_served']} scores; raw {raw:.3f}); "
        f"validation F1 threshold {threshold:.3f}.",
        (f"Conformal set at {conformal['coverage_target']:.0%} target coverage: {{{', '.join(conformal['labels'])}}}"
         + (" (filled with the most likely label)." if conformal.get("filled_from_argmax") else ".")) if conformal.get("available")
        else "Conformal quantiles are unavailable; run the research audit.",
        f"Expected loss {expected_loss:,.2f} = p × amount; review cost {cost:,.0f}. "
        + ("A review costs less than the expected loss." if expected_loss >= cost else "A review costs more than the expected loss."),
        f"Strongest contributions: {drivers}." if drivers else "No field moved the score.",
    ]
    for rule in rules["fired"]:
        refs = " ".join(f"[{ref}]" for ref in rule["policy_refs"] if ref in cited)
        reviewer.append(f"{rule['id']} {rule['severity']}: {rule['detail']} Action: {rule['action']} {refs}".strip())
    for cf in cfs:
        if cf.get("found"):
            reviewer.append(f"Counterfactual: {cf['detail']}")
    if config.get("shortcut"):
        reviewer.append("Model limit: " + config["shortcut"] + " [EXP-3.1] [MRM-2.2]")
    if route["route"] == "ROUTINE_REVIEW":
        opening = ("We have checked your claim and it is being processed normally. A reviewer will confirm it before "
                   "payment [POL-9.1].")
        body = []
    else:
        opening = ("Thank you for your claim. Before we can pay it, a member of our claims team needs to review it. "
                   "This is a routine part of how we check claims and it is not a decision that anything is wrong [SOP-4.1].")
        body = ["The reasons for the review are:"] + [f"- {REASON_TEXT[c]} ({c})" for c in codes if c in REASON_TEXT]
        documents = [DOCUMENTS_BY_REASON[c] for c in codes if c in DOCUMENTS_BY_REASON]
        if documents:
            body += ["", "You can help us finish the review sooner by sending: " + "; ".join(dict.fromkeys(documents)) + " [POL-6.1]."]
    closing = ("We decide complete claims within 15 days of receiving all documents [POL-8.1]. If you disagree with the "
               "outcome you can appeal, and a different reviewer will look at your claim [POL-8.2].")
    letter = "\n".join([opening, "", *body, "", closing]).replace("\n\n\n", "\n\n")
    return reviewer, letter


def _gemini_explanations(facts: Dict[str, Any], clauses: List[Dict[str, Any]], timeout: float = 20.0) -> Dict[str, Any]:
    if not GEMINI_KEY_POOL:
        return {"status": "unavailable", "reason": "no Gemini API key configured"}
    base = GEMINI_BASE_URL.rstrip("/").removesuffix("/openai")
    context = "\n\n".join(f"[{c['chunk_id']}] {c['heading']}: {c['text']}" for c in clauses)
    prompt = ("Facts measured by the screening system (JSON):\n" + json.dumps(facts, allow_nan=False) +
              "\n\nPolicy clauses you may cite:\n" + context +
              "\n\nWrite JSON with 'member_letter' (plain language, under 180 words, no accusation of fraud) and "
              "'reviewer_summary' (3-6 short sentences). Cite clauses as [ID] using only the ids above. "
              "Do not add facts, numbers or diagnoses that are not given.")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1, "maxOutputTokens": 1200}}
    try:
        response = requests.post(f"{base}/models/{GEMINI_MODEL}:generateContent", json=body, timeout=timeout,
                                 headers={"x-goog-api-key": GEMINI_KEY_POOL[0]}, allow_redirects=False)
        if response.status_code != 200:
            return {"status": "failed", "reason": f"HTTP {response.status_code}"}
        parts = response.json()["candidates"][0]["content"]["parts"]
        data = json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
        letter, summary = str(data["member_letter"])[:3000], str(data["reviewer_summary"])[:3000]
    except requests.RequestException:
        return {"status": "failed", "reason": "network request failed"}
    except (KeyError, IndexError, ValueError, TypeError):
        return {"status": "failed", "reason": "invalid model response"}
    check = verify_citations(letter + " " + summary, [c["chunk_id"] for c in clauses])
    if not check["valid"]:
        return {"status": "rejected", "reason": f"unsupported citations {check['unsupported']}"}
    return {"status": "ok", "model": GEMINI_MODEL, "member_letter": letter, "reviewer_summary": summary,
            "citations": check["citations"]}


def assess_claim(claim: Dict[str, Any], document: Optional[Dict[str, Any]] = None,
                 explanation_mode: str = "local") -> Dict[str, Any]:
    started = time.perf_counter()
    stages: List[Dict[str, Any]] = []

    def stage(name, t0, detail, status="PASS"):
        stages.append({"stage": name, "status": status, "latency_ms": round((time.perf_counter() - t0) * 1000, 3),
                       "detail": detail})

    t0 = time.perf_counter()
    resources = get_intake_resources()
    if not resources.get("ready") or "XGBoost" not in resources.get("ml_models", {}):
        raise RuntimeError(resources.get("error", "Intake XGBoost checkpoint unavailable"))
    model, prep = resources["ml_models"]["XGBoost"], resources["preprocessor"]
    names = resources["contract"].get("features") or list(prep.get_feature_names_out())
    config = serving_config()
    features = np.asarray(prep.transform(build_intake_frame(claim)), dtype=np.float32)
    raw = float(model.predict_proba(features)[0, 1])
    p = float(_calibrate(np.array([raw]), config)[0])
    threshold = config["f1_threshold"]
    amount = float(claim.get("ClaimAmount") or 0.0)
    cost = config["investigation_cost"]
    expected_loss = p * amount
    stage("Intake XGBoost score", t0, f"p = {p:.4f} ({config['calibration_served']}); threshold {threshold:.3f}")

    t0 = time.perf_counter()
    shap = treeshap(model, features, names, claim)
    stage("TreeSHAP attribution", t0, f"additivity error {shap['additivity_error']:.1e}")

    t0 = time.perf_counter()
    conformal = conformal_set(p, config)
    stage("Conformal prediction set", t0,
          f"{{{', '.join(conformal['labels'])}}} at α = {conformal['alpha']}" if conformal["available"] else "quantiles unavailable",
          "PASS" if conformal["available"] else "UNAVAILABLE")

    t0 = time.perf_counter()
    cfs = counterfactuals(model, prep, claim, threshold, config)
    stage("Counterfactual search", t0, f"{sum(c['found'] for c in cfs)} of {len(cfs)} fields can change the outcome")

    t0 = time.perf_counter()
    rules = evaluate_rules(claim, document)
    stage("Rules engine", t0, f"{rules['fired_count']} rule(s) fired; rule risk {rules['rule_risk_pct']}%")

    t0 = time.perf_counter()
    evidence = evidence_for_claim(claim, rules["fired"])
    stage("Policy retrieval (BM25 + TF-IDF, RRF)", t0, f"{len(evidence['clauses'])} clauses cited")

    route = _route(p, threshold, expected_loss, cost, conformal, rules)
    codes = _reason_codes(p, threshold, conformal, rules)
    t0 = time.perf_counter()
    reviewer, letter = _templates(claim, p, raw, threshold, cost, expected_loss, conformal, shap, cfs, rules,
                                  evidence, route, codes, config)
    explanation = {"engine": "local template", "reviewer_summary": reviewer, "member_letter": letter,
                   "citation_check": verify_citations(" ".join(reviewer) + " " + letter,
                                                      [c["chunk_id"] for c in evidence["clauses"]] +
                                                      ["SOP-1.2", "SOP-2.1", "SOP-4.1", "POL-6.1", "POL-8.1", "POL-8.2",
                                                       "POL-9.1", "EXP-3.1", "MRM-2.2"])}
    if explanation_mode == "gemini":
        facts = {"route": route["route"], "priority": route["priority"], "probability": round(p, 4),
                 "expected_loss": round(expected_loss, 2), "review_cost": cost, "reason_codes": codes,
                 "conformal_labels": conformal.get("labels"),
                 "top_drivers": [{k: f[k] for k in ("label", "value", "direction")} for f in shap["fields"][:4]],
                 "rules": [{k: r[k] for k in ("id", "severity", "detail")} for r in rules["fired"]]}
        generated = _gemini_explanations(facts, evidence["clauses"])
        if generated.get("status") == "ok":
            explanation.update(engine=f"Gemini ({generated['model']}) grounded on cited clauses",
                               member_letter=generated["member_letter"],
                               reviewer_summary=[generated["reviewer_summary"], *reviewer[1:]],
                               citation_check=verify_citations(generated["member_letter"] + generated["reviewer_summary"],
                                                               [c["chunk_id"] for c in evidence["clauses"]]))
        explanation["llm_attempt"] = generated
        stage("Grounded explanation (Gemini)", t0, generated.get("reason") or "citations verified",
              "PASS" if generated.get("status") == "ok" else "FALLBACK")
    else:
        stage("Explanation", t0, "local template with verified citations", "LOCAL")

    return {
        "model": {"checkpoint": "submission/models/intake/XGBoost.joblib", "feature_count": int(features.shape[1]),
                  "calibration_served": config["calibration_served"], "parameters_source": config["source"]},
        "probability": round(p, 6), "raw_probability": round(raw, 6), "threshold": round(threshold, 6),
        "model_flag": p >= threshold,
        "expected_loss": round(expected_loss, 2), "investigation_cost": cost,
        "bayes_review": expected_loss >= cost,
        "conformal": conformal, "treeshap": shap, "counterfactuals": cfs,
        "rules": rules, "policy_evidence": evidence, "route": route, "reason_codes": codes,
        "reason_text": {code: REASON_TEXT[code] for code in codes if code in REASON_TEXT},
        "explanation": explanation, "model_limit": config.get("shortcut"),
        "requires_human_review": True,
        "telemetry": {"run_type": "claim_intelligence", "stages": stages,
                      "total_latency_ms": round((time.perf_counter() - started) * 1000, 2)},
    }
