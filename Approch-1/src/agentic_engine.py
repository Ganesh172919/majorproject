"""
Unified Tool-Using Agentic AI, 28-Feature Intake & Cross-Approach Catalog Engine.
=================================================================================
Implements:
  1. Real 28-feature Cluster-Free Intake Regime Inference (5 Classical ML + 3 PyTorch DL checkpoints).
  2. Real K-Nearest Neighbors (K=5) historical similarity search over the training partition
     in `Health Insurance Fraud Claims.xlsx`.
  3. Deterministic Clinical & Actuarial Fraud Policy Rulebook (`run_fraud_rules`).
  4. 7-Tool Multi-Agent Investigation Orchestrator (following LLD Section 47 contracts):
       - get_claim_details
       - run_ml_predictions
       - run_dl_predictions
       - run_fraud_rules
       - find_similar_claims
       - compare_models
       - get_explanations
     Strictly separating quantitative tool evidence from agentic narrative.
  5. Live Deep Learning Lab, 4-Regime 32-Model Matrix & Unified Documentation Readers.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional
import datetime
import hashlib
import json
import logging
import sys
import time

import joblib
import numpy as np
import pandas as pd
import torch
from scipy.special import expit

from .money import format_model_money
from .config import RAW_DATA_PATH
from .inference_integrity import InferenceIntegrityError, classifier_scores, require_finite_logit

logger = logging.getLogger(__name__)

APPROACH_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APPROACH_ROOT.parent
SUBMISSION_DIR = PROJECT_ROOT / "submission"
INTAKE_MODELS_DIR = SUBMISSION_DIR / "models" / "intake"
DL_ROOT = PROJECT_ROOT / "Approch-2-DL"
DL_SCRIPTS_DIR = DL_ROOT / "scripts"

if str(DL_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(DL_SCRIPTS_DIR))


def _safe_float(val: Any, default: float = 0.0) -> float:
    try:
        v = float(val)
        return v if np.isfinite(v) else default
    except Exception:
        return default


def _extract_date_parts(claim_date_raw: Any) -> Dict[str, Any]:
    s = str(claim_date_raw or "2024-03-15")[:10]
    try:
        dt = pd.to_datetime(s)
        return {
            "ClaimYear": int(dt.year),
            "ClaimMonth": int(dt.month),
            "ClaimDayOfWeek": int(dt.dayofweek),
            "is_weekend": bool(dt.dayofweek >= 5),
            "quarter": int((dt.month - 1) // 3 + 1),
            "date_str": s,
        }
    except Exception:
        return {
            "ClaimYear": 2024,
            "ClaimMonth": 3,
            "ClaimDayOfWeek": 4,
            "is_weekend": False,
            "quarter": 1,
            "date_str": "2024-03-15",
        }


@lru_cache(maxsize=1)
def get_intake_thresholds() -> Dict[str, float]:
    """Read validation-selected thresholds for 28-feature intake models from metrics.csv."""
    defaults = {
        "XGBoost": 0.50,
        "RandomForest": 0.4167,
        "GradientBoosting": 0.50,
        "SVM": 0.50,
        "LogisticRegression": 0.50,
        "MLP": 0.50,
        "ResidualMLP": 0.50,
        "CNN1D": 0.50,
    }
    csv_path = SUBMISSION_DIR / "results" / "metrics.csv"
    if not csv_path.exists():
        return defaults
    try:
        df = pd.read_csv(csv_path)
        sub = df[(df["scenario"] == "intake") & (df["split"] == "test") & (df["policy"] == "validation_f1")]
        for _, row in sub.iterrows():
            m = str(row["model"])
            thr = _safe_float(row.get("threshold"), defaults.get(m, 0.50))
            defaults[m] = round(thr, 4)
    except Exception:
        pass
    return defaults


@lru_cache(maxsize=1)
def get_intake_resources() -> Dict[str, Any]:
    """Load and cache the 28-feature Cluster-Free Intake preprocessor and ML + DL models."""
    prep_path = INTAKE_MODELS_DIR / "preprocessor.joblib"
    contract_path = INTAKE_MODELS_DIR / "contract.json"
    if not prep_path.exists():
        return {"ready": False, "error": f"Intake preprocessor missing at {prep_path}"}

    artifact_sha256 = {}
    def load_intake(path):
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        loaded = joblib.load(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != before:
            raise InferenceIntegrityError('Intake artifact changed while loading')
        artifact_sha256[path.name] = before
        return loaded
    prep = load_intake(prep_path)
    contract = json.loads(contract_path.read_text(encoding="utf-8")) if contract_path.exists() else {}

    ml_models: Dict[str, Any] = {}
    for name in ["XGBoost", "RandomForest", "GradientBoosting", "SVM", "LogisticRegression"]:
        p = INTAKE_MODELS_DIR / f"{name}.joblib"
        if p.exists():
            loaded = load_intake(p)
            # Old checkpoints can request every CPU core. Bound parallelism in
            # serving so a single browser evaluation leaves other routes usable.
            if hasattr(loaded, "get_params") and "n_jobs" in loaded.get_params():
                loaded.set_params(n_jobs=1)
            ml_models[name] = loaded

    dl_models: Dict[str, torch.nn.Module] = {}
    try:
        from submission_models import make_model

        for name in ["CNN1D", "ResidualMLP", "MLP"]:
            ckpt_p = INTAKE_MODELS_DIR / f"{name}.pt"
            if ckpt_p.exists():
                ckpt = torch.load(ckpt_p, map_location="cpu", weights_only=False)
                dim = int(ckpt.get("input_dim", 28))
                net = make_model(name, dim)
                sd = ckpt.get("state_dict") or ckpt.get("model_state_dict")
                net.load_state_dict(sd)
                net.eval()
                dl_models[name] = net
    except Exception as exc:
        return {"ready": False, "error": f"Intake DL load error: {exc}"}

    return {
        "ready": True,
        "preprocessor": prep,
        "contract": contract,
        "ml_models": ml_models,
        "dl_models": dl_models,
        "thresholds": get_intake_thresholds(),
        "artifact_sha256": artifact_sha256,
    }


def evaluate_intake_suite(claim_dict: Dict[str, Any], *, tree_only: bool = False) -> Dict[str, Any]:
    """
    Execute the 28-Feature Cluster-Free Intake Regime (omits `Cluster`) across
    5 Classical ML models and 3 PyTorch DL architectures. The amount
    counterfactual needs only the three trees used in the intake tree mean.
    """
    res = get_intake_resources()
    if not res.get("ready"):
        return {"ready": False, "error": res.get("error", "Intake models unavailable")}

    frame = build_intake_frame(claim_dict)
    feat = np.asarray(res["preprocessor"].transform(frame), dtype=np.float32)
    return _score_intake_features(res, feat, tree_only)


def build_intake_frame(claim_dict: Dict[str, Any]) -> pd.DataFrame:
    """One-row raw frame for the 28-feature intake preprocessor (no Cluster)."""
    dparts = _extract_date_parts(claim_dict.get("ClaimDate"))
    row = {
        "ClaimAmount": _safe_float(claim_dict.get("ClaimAmount"), 1000.0),
        "PatientAge": int(_safe_float(claim_dict.get("PatientAge"), 45)),
        "PatientIncome": _safe_float(claim_dict.get("PatientIncome"), 50000.0),
        "ClaimYear": dparts["ClaimYear"],
        "ClaimMonth": dparts["ClaimMonth"],
        "ClaimDayOfWeek": dparts["ClaimDayOfWeek"],
        "PatientGender": str(claim_dict.get("PatientGender", "F")),
        "ProviderSpecialty": str(claim_dict.get("ProviderSpecialty", "General Practice")),
        "PatientMaritalStatus": str(claim_dict.get("PatientMaritalStatus", "Married")),
        "PatientEmploymentStatus": str(claim_dict.get("PatientEmploymentStatus", "Employed")),
        "ClaimType": str(claim_dict.get("ClaimType", "Outpatient")),
        "ClaimSubmissionMethod": str(claim_dict.get("ClaimSubmissionMethod", "Online")),
    }
    return pd.DataFrame([row])


def _score_intake_features(res: Dict[str, Any], feat: np.ndarray, tree_only: bool) -> Dict[str, Any]:
    if feat.ndim != 2 or feat.shape[0] != 1 or not np.isfinite(feat).all():
        raise InferenceIntegrityError('Invalid intake feature matrix')
    thresholds = res["thresholds"]

    ml_out: Dict[str, Any] = {}
    ml_probs: List[float] = []
    tree_names = ("XGBoost", "RandomForest", "GradientBoosting")
    for name, mdl in res["ml_models"].items():
        if tree_only and name not in tree_names:
            continue
        t0 = time.perf_counter()
        prob = float(classifier_scores(mdl, feat)[0])
        lat = (time.perf_counter() - t0) * 1000.0
        thr = thresholds.get(name, 0.5)
        pred = 1 if prob >= thr else 0
        ml_probs.append(prob)
        ml_out[name] = {
            "probability": round(prob, 4),
            "threshold": thr,
            "prediction": pred,
            "verdict": "Fraud" if pred == 1 else "Legitimate",
            "latency_ms": round(lat, 3),
        }

    dl_out: Dict[str, Any] = {}
    dl_probs: List[float] = []
    tensor_x = torch.from_numpy(feat)
    with torch.inference_mode():
        for name, net in ({} if tree_only else res["dl_models"]).items():
            t0 = time.perf_counter()
            logit = net(tensor_x)
            require_finite_logit(logit)
            prob = float(torch.sigmoid(logit).item())
            if not np.isfinite(prob):
                continue
            lat = (time.perf_counter() - t0) * 1000.0
            thr = thresholds.get(name, 0.5)
            pred = 1 if prob >= thr else 0
            dl_probs.append(prob)
            dl_out[name] = {
                "probability": round(prob, 4),
                "threshold": thr,
                "prediction": pred,
                "verdict": "Fraud" if pred == 1 else "Legitimate",
                "latency_ms": round(lat, 3),
            }

    tree_probs = [ml_out[k]["probability"] for k in tree_names if k in ml_out]
    if not ml_probs:
        return {"ready": False, "error": "No usable intake model scores"}
    intake_ml_champion_pct = round(float(np.mean(tree_probs)) * 100.0, 1) if tree_probs else round(float(np.mean(ml_probs)) * 100.0, 1)
    # No neural checkpoint -> no neural score (never a substitute 50 %).
    intake_dl_mean_pct = round(float(np.mean(dl_probs)) * 100.0, 1) if dl_probs else None
    combined_verdict = "Fraud" if (intake_ml_champion_pct >= 50.0
                                   or (intake_dl_mean_pct is not None and intake_dl_mean_pct >= 50.0)) else "Legitimate"

    return {
        "ready": True,
        "feature_count": int(feat.shape[1]),
        "contract_mode": "28-Feature Realistic Intake (Excludes Cluster)",
        "ml_intake": ml_out,
        "dl_intake": dl_out,
        "intake_tree_consensus_pct": intake_ml_champion_pct,
        "intake_dl_mean_pct": intake_dl_mean_pct,
        "intake_consensus_verdict": combined_verdict,
    }


@lru_cache(maxsize=1)
def get_historical_knn_index() -> Dict[str, Any]:
    """
    Build a standardized feature index from the 4,500 empirical claims in
    `Health Insurance Fraud Claims.xlsx` (excluding Cluster & post-adjudication ClaimStatus).
    """
    if not RAW_DATA_PATH.exists():
        return {"ready": False, "error": f"Dataset missing at {RAW_DATA_PATH}"}

    df = pd.read_excel(RAW_DATA_PATH)
    # Neighbor labels are a supervised signal. Index only the same training rows
    # as the learned baseline; indexing the workbook leaks held-out labels.
    from sklearn.model_selection import train_test_split
    training_indices, _ = train_test_split(
        np.arange(len(df)), test_size=0.30, random_state=42,
        stratify=(df["ClaimLegitimacy"] == "Fraud").astype(int),
    )
    df = df.iloc[training_indices]
    records = []
    # Encode categorical maps identically for vector similarity
    spec_list = ["Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"]
    type_list = ["Emergency", "Inpatient", "Outpatient", "Routine"]
    meth_list = ["Online", "Paper", "Phone"]
    gend_list = ["F", "M"]

    vecs = []
    for idx, row in df.iterrows():
        amt = _safe_float(row.get("ClaimAmount"), 0.0)
        inc = max(_safe_float(row.get("PatientIncome"), 50000.0), 1.0)
        age = _safe_float(row.get("PatientAge"), 45.0)
        spec = str(row.get("ProviderSpecialty", "General Practice"))
        ctype = str(row.get("ClaimType", "Outpatient"))
        meth = str(row.get("ClaimSubmissionMethod", "Online"))
        gend = str(row.get("PatientGender", "F"))
        label_raw = str(row.get("ClaimLegitimacy", "Legitimate"))
        is_fraud = 1 if "fraud" in label_raw.lower() else 0

        ratio = min(amt / inc, 2.0)
        vec = (
            [np.log1p(amt), np.log1p(inc), age / 100.0, ratio]
            + [1.5 if spec == s else 0.0 for s in spec_list]
            + [1.5 if ctype == t else 0.0 for t in type_list]
            + [0.8 if meth == m else 0.0 for m in meth_list]
            + [0.5 if gend == g else 0.0 for g in gend_list]
        )
        vecs.append(vec)
        records.append({
            "dataset_row": int(idx) + 1,
            "claim_id": str(row.get("ClaimID", f"ROW-{idx+1}")),
            "patient_age": int(age),
            "patient_gender": gend,
            "patient_income": round(inc, 2),
            "claim_amount": round(amt, 2),
            "income_ratio_pct": round((amt / inc) * 100.0, 1),
            "provider_specialty": spec,
            "claim_type": ctype,
            "submission_method": meth,
            "claim_date": str(row.get("ClaimDate", ""))[:10],
            "ground_truth": "Fraud" if is_fraud == 1 else "Legitimate",
            "is_fraud": is_fraud,
        })

    # Training-only peer medians per (specialty, claim type): the reference
    # amount used by the counterfactual tool. Held-out rows are never used.
    peer_frame = pd.DataFrame(records)
    peer_medians = {
        f"{spec}|{ctype}": float(value)
        for (spec, ctype), value in peer_frame.groupby(["provider_specialty", "claim_type"])["claim_amount"].median().items()
    }

    mat = np.asarray(vecs, dtype=np.float32)
    mean_v = mat.mean(axis=0)
    std_v = np.where(mat.std(axis=0) < 1e-6, 1.0, mat.std(axis=0))
    norm_mat = (mat - mean_v) / std_v
    norms = np.linalg.norm(norm_mat, axis=1, keepdims=True)
    norms = np.where(norms < 1e-8, 1.0, norms)
    unit_mat = norm_mat / norms

    return {
        "ready": True,
        "count": len(records),
        "retrieval_partition": "training only; stratified 70%, seed 42",
        "records": records,
        "peer_medians": peer_medians,
        "unit_matrix": unit_mat,
        "mean_v": mean_v,
        "std_v": std_v,
        "spec_list": spec_list,
        "type_list": type_list,
        "meth_list": meth_list,
        "gend_list": gend_list,
    }


def find_similar_historical_claims(claim_dict: Dict[str, Any], k: int = 5) -> Dict[str, Any]:
    """Retrieve the top-k closest empirical claims using cosine similarity on cluster-free attributes."""
    idx_data = get_historical_knn_index()
    if not idx_data.get("ready"):
        return {"ready": False, "neighbors": [], "error": idx_data.get("error")}

    amt = _safe_float(claim_dict.get("ClaimAmount"), 0.0)
    inc = max(_safe_float(claim_dict.get("PatientIncome"), 50000.0), 1.0)
    age = _safe_float(claim_dict.get("PatientAge"), 45.0)
    spec = str(claim_dict.get("ProviderSpecialty", "General Practice"))
    ctype = str(claim_dict.get("ClaimType", "Outpatient"))
    meth = str(claim_dict.get("ClaimSubmissionMethod", "Online"))
    gend = str(claim_dict.get("PatientGender", "F"))

    ratio = min(amt / inc, 2.0)
    q = np.asarray(
        [np.log1p(amt), np.log1p(inc), age / 100.0, ratio]
        + [1.5 if spec == s else 0.0 for s in idx_data["spec_list"]]
        + [1.5 if ctype == t else 0.0 for t in idx_data["type_list"]]
        + [0.8 if meth == m else 0.0 for m in idx_data["meth_list"]]
        + [0.5 if gend == g else 0.0 for g in idx_data["gend_list"]],
        dtype=np.float32,
    )
    qn = (q - idx_data["mean_v"]) / idx_data["std_v"]
    qn_norm = np.linalg.norm(qn)
    q_unit = qn / (qn_norm if qn_norm > 1e-8 else 1.0)

    sims = idx_data["unit_matrix"] @ q_unit
    top_indices = np.argsort(sims)[::-1][:k]

    neighbors = []
    fraud_hits = 0
    for i in top_indices:
        rec = dict(idx_data["records"][int(i)])
        sim_score = float(sims[int(i)])
        rec["similarity_pct"] = round(max(min((sim_score + 1.0) * 50.0, 99.9), 0.0), 1)
        if rec["is_fraud"] == 1:
            fraud_hits += 1
        neighbors.append(rec)

    return {
        "ready": True,
        "corpus_size": idx_data["count"],
        "k": k,
        "neighbor_fraud_count": fraud_hits,
        "neighbor_fraud_rate_pct": round((fraud_hits / max(k, 1)) * 100.0, 1),
        "neighbors": neighbors,
    }


def run_deterministic_fraud_rules(claim_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute the deterministic clinical & actuarial rulebook without relying blindly on Cluster.
    Each triggered rule documents exact numeric evidence.
    """
    amount = _safe_float(claim_dict.get("ClaimAmount"), 0.0)
    income = max(_safe_float(claim_dict.get("PatientIncome"), 50000.0), 1.0)
    age = int(_safe_float(claim_dict.get("PatientAge"), 45))
    specialty = str(claim_dict.get("ProviderSpecialty", "General Practice"))
    claim_type = str(claim_dict.get("ClaimType", "Outpatient"))
    method = str(claim_dict.get("ClaimSubmissionMethod", "Online"))
    dparts = _extract_date_parts(claim_dict.get("ClaimDate"))

    ratio_pct = (amount / income) * 100.0
    triggered: List[Dict[str, Any]] = []
    passed: List[str] = []

    if ratio_pct >= 20.0:
        triggered.append({
            "rule_id": "RULE_INCOME_RATIO_EXTREME",
            "severity": "HIGH",
            "metric": f"{ratio_pct:.1f}%",
            "detail": f"Claim amount equals {ratio_pct:.1f}% of stated income (vs 5.5% legit empirical mean; 24.0% fraud mean).",
        })
    elif ratio_pct >= 12.5:
        triggered.append({
            "rule_id": "RULE_INCOME_RATIO_ELEVATED",
            "severity": "MEDIUM",
            "metric": f"{ratio_pct:.1f}%",
            "detail": f"Claim-to-income ratio of {ratio_pct:.1f}% exceeds standard 10% clinical ceiling.",
        })
    else:
        passed.append(f"RULE_INCOME_RATIO_OK ({ratio_pct:.1f}% within <12.5% norm)")

    if specialty == "Pediatrics" and age >= 19:
        triggered.append({
            "rule_id": "RULE_AGE_SPECIALTY_CONCORDANCE",
            "severity": "HIGH",
            "metric": f"Age {age}y / Pediatrics",
            "detail": f"Adult subscriber (age {age}) billed under Pediatrics specialty taxonomy.",
        })
    else:
        passed.append(f"RULE_AGE_SPECIALTY_OK (age {age}y concordant with {specialty})")

    if claim_type == "Routine" and amount >= 6500.0:
        triggered.append({
            "rule_id": "RULE_ROUTINE_UPCODING",
            "params": {"amount_units": amount, "threshold_units": 6500},
            "severity": "HIGH",
            "metric": format_model_money(amount),
            "detail": f"Routine encounter billed at {format_model_money(amount)} meets the study billing threshold; verify the procedure/package code.",
        })
    elif amount >= 15000.0:
        triggered.append({
            "rule_id": "RULE_HIGH_COST_INPATIENT",
            "params": {"amount_units": amount, "threshold_units": 15000},
            "severity": "MEDIUM",
            "metric": format_model_money(amount),
            "detail": f"Procedure charge {format_model_money(amount)} exceeds the {format_model_money(15000)} study review threshold.",
        })
    else:
        passed.append(f"RULE_TARIFF_CEILING_OK ({format_model_money(amount)} within the study {claim_type} band)")

    if claim_type == "Emergency" and 0 < amount < 200.0:
        triggered.append({
            "rule_id": "RULE_EMERGENCY_SPLIT_BILLING",
            "params": {"amount_units": amount, "threshold_units": 200},
            "severity": "MEDIUM",
            "metric": format_model_money(amount),
            "detail": f"Emergency charge {format_model_money(amount)} is below the {format_model_money(200)} study threshold; verify source records.",
        })

    if income <= 53000.0 and amount >= 6000.0:
        triggered.append({
            "rule_id": "RULE_INCOME_BAND_BILLING_SKEW",
            "params": {"amount_units": amount, "income_units": income, "threshold_units": 6000, "income_threshold_units": 53000},
            "severity": "HIGH",
            "metric": f"Income {format_model_money(income)} / Amount {format_model_money(amount)}",
            "detail": f"Annual income is at most {format_model_money(53000)} alongside elevated claim cost, triggering a study screening rule.",
        })

    if method == "Paper" and amount >= 8000.0:
        triggered.append({
            "rule_id": "RULE_PAPER_CHANNEL_HIGH_VALUE",
            "params": {"amount_units": amount, "threshold_units": 8000},
            "severity": "MEDIUM",
            "metric": f"Paper / {format_model_money(amount)}",
            "detail": "The study rule requests review of the hospital bill and claim form for a high-value paper submission.",
        })

    if dparts["is_weekend"] and claim_type == "Routine":
        triggered.append({
            "rule_id": "RULE_WEEKEND_ROUTINE_AUDIT",
            "severity": "LOW",
            "metric": dparts["date_str"],
            "detail": "Routine scheduled claim recorded on weekend calendar date.",
        })

    high_cnt = sum(1 for r in triggered if r["severity"] == "HIGH")
    med_cnt = sum(1 for r in triggered if r["severity"] == "MEDIUM")
    rule_score = min(0.05 + high_cnt * 0.28 + med_cnt * 0.14, 0.96)

    return {
        "triggered_rules": triggered,
        "passed_rules": passed,
        "triggered_count": len(triggered),
        "high_severity_count": high_cnt,
        "rule_risk_score_pct": round(rule_score * 100.0, 1),
    }


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


# Evidence weights for the fused Agent K score (unchanged from the published
# benchmark). When a signal is unavailable its weight is removed and the
# remaining weights are rescaled, instead of substituting a 50 % placeholder.
FUSION_WEIGHTS = {
    "Intake_ML_28_NoCluster": 0.30,
    "Baseline_ML_29": 0.25,
    "PyTorch_DL_29": 0.20,
    "Deterministic_Rules": 0.15,
    "Historical_KNN_Rate": 0.10,
}

RULE_REVIEW_ACTIONS = {
    "RULE_AGE_SPECIALTY_CONCORDANCE": "Verify the patient age and the provider specialty against the encounter record.",
    "RULE_ROUTINE_UPCODING": "Compare the billed procedure codes with the itemized statement and encounter documentation.",
    "RULE_HIGH_COST_INPATIENT": "Reconcile the itemized charges with the procedure and authorization records.",
    "RULE_EMERGENCY_SPLIT_BILLING": "Check for related claims from the same emergency encounter.",
    "RULE_PAPER_CHANNEL_HIGH_VALUE": "Match the paper bill to the provider submission record.",
    "RULE_WEEKEND_ROUTINE_AUDIT": "Verify the encounter date against the appointment or service record.",
    "RULE_INCOME_RATIO_EXTREME": "Verify the submitted amount and income against their source records.",
    "RULE_INCOME_RATIO_ELEVATED": "Verify the submitted amount and income against their source records.",
    "RULE_INCOME_BAND_BILLING_SKEW": "Verify the submitted amount and income against their source records.",
}


def fuse_agentic_signals(signals: Dict[str, Optional[float]]) -> Dict[str, Any]:
    """Weighted mean over the signals that were actually measured.

    With every signal present this is exactly the original
    ``0.30*intake + 0.25*baseline + 0.20*DL + 0.15*rules + 0.10*KNN``.
    """
    used = {key: weight for key, weight in FUSION_WEIGHTS.items()
            if (value := signals.get(key)) is not None and np.isfinite(value) and 0 <= value <= 100}
    total = sum(used.values())
    if total <= 0:
        return {"fused_pct": None, "weights_used": {}, "missing_signals": list(FUSION_WEIGHTS)}
    fused = sum(float(signals[k]) * w for k, w in used.items()) / total
    return {
        "fused_pct": round(min(max(fused, 0.5), 99.5), 1),
        "weights_used": {k: round(w / total, 4) for k, w in used.items()},
        "missing_signals": [k for k in FUSION_WEIGHTS if k not in used],
    }


def run_counterfactual_amount_check(claim_dict: Dict[str, Any], intake_suite: Dict[str, Any]) -> Dict[str, Any]:
    """Deep-dive tool: would the cluster-free models still flag this claim at a typical amount?

    The claim amount is replaced by the training-only median amount for the same
    (specialty, claim type) and the 28-feature intake tree models are re-run.
    A large drop means the risk is mainly driven by the billed amount; a small
    drop means other attributes (income, age, channel, date) carry the signal.
    """
    idx = get_historical_knn_index()
    if not idx.get("ready") or not intake_suite.get("ready"):
        return {"ready": False, "reason": "intake models or training index unavailable"}
    key = f"{claim_dict.get('ProviderSpecialty', 'General Practice')}|{claim_dict.get('ClaimType', 'Outpatient')}"
    median_amount = idx.get("peer_medians", {}).get(key)
    if median_amount is None:
        return {"ready": False, "reason": f"no training peers for {key}"}
    counterfactual = {**claim_dict, "ClaimAmount": round(median_amount, 2)}
    rescored = evaluate_intake_suite(counterfactual, tree_only=True)
    if not rescored.get("ready"):
        return {"ready": False, "reason": "Counterfactual tree predictions unavailable"}
    original_pct = float(intake_suite["intake_tree_consensus_pct"])
    new_pct = float(rescored["intake_tree_consensus_pct"])
    delta = round(new_pct - original_pct, 1)
    amount_driven = original_pct >= 50.0 and new_pct < 50.0
    if amount_driven:
        interpretation = "Replacing the amount moved the tree score below the review threshold."
    elif original_pct < 50.0 <= new_pct:
        interpretation = "Replacing the amount moved the tree score above the review threshold."
    elif new_pct >= 50.0:
        interpretation = "Both amounts scored at or above the review threshold."
    else:
        interpretation = "Both amounts scored below the review threshold."
    return {
        "ready": True,
        "peer_group": key,
        "peer_median_amount": round(median_amount, 2),
        "submitted_amount": round(_safe_float(claim_dict.get("ClaimAmount")), 2),
        "original_intake_tree_pct": original_pct,
        "counterfactual_intake_tree_pct": new_pct,
        "delta_pct_points": delta,
        "amount_driven": amount_driven,
        "interpretation": interpretation,
    }


def run_agentic_investigation(
    claim_dict: Dict[str, Any],
    ml_results: Optional[Dict[str, Any]] = None,
    dl_suite: Optional[Dict[str, Any]] = None,
    intake_suite: Optional[Dict[str, Any]] = None,
    xai_explanation: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Agent K: observe -> act -> reflect investigation over measured evidence.

    Seven core tools always run in a fixed order. After ``compare_models`` the
    agent *reflects* on what it observed: when the fused score is borderline
    (35-65 %), models disagree, or the signal spread is >= 40 points, it plans
    an extra ``counterfactual_amount_check`` tool. That deep-dive adds evidence
    and changes the recommended review route, but never the fused score, so the
    published benchmark numbers stay comparable. Every tool records its own
    start timestamp and latency; ``plan`` explains why each step ran.
    """
    tool_trace: List[Dict[str, Any]] = []
    plan: List[Dict[str, str]] = []

    def record(tool: str, stage: int, started_at: str, t0: float, ok: bool, summary: str, **extra: Any) -> None:
        tool_trace.append({
            "tool": tool, "stage": stage, "status": "SUCCESS" if ok else "DEGRADED",
            "started_at": started_at, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            "summary": summary, **extra,
        })

    # Tool 1: get_claim_details
    started_at, t0 = _utc_now(), time.perf_counter()
    amt = _safe_float(claim_dict.get("ClaimAmount"), 0.0)
    inc = max(_safe_float(claim_dict.get("PatientIncome"), 50000.0), 1.0)
    age = int(_safe_float(claim_dict.get("PatientAge"), 45))
    ratio_pct = round((amt / inc) * 100.0, 1)
    dparts = _extract_date_parts(claim_dict.get("ClaimDate"))
    details_summary = (
        f"Normalized {format_model_money(amt)} {claim_dict.get('ClaimType', 'Outpatient')} claim "
        f"({claim_dict.get('ProviderSpecialty', 'General Practice')}), {age}y/{claim_dict.get('PatientGender', 'F')}, "
        f"claim/income={ratio_pct:.1f}%, {dparts['date_str']} (weekend={dparts['is_weekend']})."
    )
    record("get_claim_details", 1, started_at, t0, amt >= 0, details_summary)
    plan.append({"step": "get_claim_details", "decision": "run", "reason": "Always first: normalise the intake record."})

    # Tool 2: run_ml_predictions (29-feat Baseline + 28-feat Intake)
    started_at, t0 = _utc_now(), time.perf_counter()
    if intake_suite is None:
        intake_suite = evaluate_intake_suite(claim_dict)
    base_xgb = (ml_results or {}).get("XGBoost", {}).get("probability")
    base_rf = (ml_results or {}).get("RandomForest", {}).get("probability")
    base_vals = [float(v["probability"]) for k, v in (ml_results or {}).items()
                 if k != "DenseMLP" and isinstance(v, dict) and v.get("probability") is not None]
    base_ml_pct = round((float(np.mean(base_vals)) * 100.0), 1) if base_vals else None
    intake_ml_pct = float(intake_suite.get("intake_tree_consensus_pct")) if intake_suite.get("ready") else None
    ml_summary = (
        (f"Baseline-29 ML mean={base_ml_pct:.1f}% (XGBoost={round((base_xgb or 0)*100,1)}%, RF={round((base_rf or 0)*100,1)}%); "
         if base_ml_pct is not None else "Baseline-29 ML scores unavailable; ")
        + (f"Cluster-Free Intake-28 tree mean={intake_ml_pct:.1f}%." if intake_ml_pct is not None else "Intake-28 suite unavailable.")
    )
    record("run_ml_predictions", 2, started_at, t0, bool(base_vals) and intake_ml_pct is not None, ml_summary)
    plan.append({"step": "run_ml_predictions", "decision": "run", "reason": "Primary learned evidence (both feature contracts)."})

    # Tool 3: run_dl_predictions (5 PyTorch checkpoints + 28-feat Intake DL)
    started_at, t0 = _utc_now(), time.perf_counter()
    dl_models = (dl_suite or {}).get("models", {})
    cnn_p = (dl_models.get("CNN1D") or {}).get("probability")
    tab_p = (dl_models.get("TabTransformer") or {}).get("probability")
    ae_p = (dl_models.get("Autoencoder") or {}).get("probability")
    raw_dl = (dl_suite or {}).get("mean_dl_risk_pct")
    supervised_dl_pct = float(raw_dl) if (raw_dl is not None and dl_models) else None
    raw_intake_dl = intake_suite.get("intake_dl_mean_pct") if intake_suite.get("ready") else None
    intake_dl_pct = float(raw_intake_dl) if raw_intake_dl is not None else None
    if supervised_dl_pct is not None:
        cnn = f"{cnn_p:.1%}" if cnn_p is not None else "unavailable"
        tab = f"{tab_p:.1%}" if tab_p is not None else "unavailable"
        anomaly = f"{ae_p:.1%}" if ae_p is not None else "unavailable"
        dl_summary = (
            f"Supervised PyTorch mean={supervised_dl_pct:.1f}% (CNN1D={cnn}, TabTransformer={tab}); "
            f"Autoencoder MSE anomaly score={anomaly}; "
            + (f"Intake-28 DL mean={intake_dl_pct:.1f}%." if intake_dl_pct is not None else "")
        ).strip()
    else:
        dl_summary = "PyTorch checkpoints unavailable for this run; DL evidence excluded from fusion."
    unavailable_dl = (dl_suite or {}).get("unavailable_models", [])
    if unavailable_dl:
        dl_summary += f" Unavailable checkpoints: {', '.join(unavailable_dl)}."
    record("run_dl_predictions", 2, started_at, t0, bool(dl_models) and not unavailable_dl, dl_summary)
    plan.append({"step": "run_dl_predictions", "decision": "run", "reason": "Independent neural evidence on the same contract."})

    # Tool 4: run_fraud_rules
    started_at, t0 = _utc_now(), time.perf_counter()
    rules_res = run_deterministic_fraud_rules(claim_dict)
    rule_summary = (
        f"Triggered {rules_res['triggered_count']} clinical/actuarial rule(s) "
        f"(High={rules_res['high_severity_count']}), deterministic rule risk={rules_res['rule_risk_score_pct']}%."
    )
    record("run_fraud_rules", 2, started_at, t0, True, rule_summary)
    plan.append({"step": "run_fraud_rules", "decision": "run", "reason": "Transparent policy checks a reviewer can audit."})

    # Tool 5: find_similar_claims
    started_at, t0 = _utc_now(), time.perf_counter()
    try:
        sim_res = find_similar_historical_claims(claim_dict, k=5)
    except (OSError, ValueError, RuntimeError):
        logger.exception("Agent K training retrieval failed")
        sim_res = {"ready": False, "error": "Training retrieval could not complete"}
    sim_summary = (
        f"Retrieved {sim_res.get('k', 5)} closest historical neighbors from {sim_res.get('corpus_size', 0):,} claims: "
        f"{sim_res.get('neighbor_fraud_count', 0)}/5 labelled Fraud in the workbook ({sim_res.get('neighbor_fraud_rate_pct', 0.0)}%)."
        if sim_res.get("ready")
        else f"Historical retrieval unavailable: {sim_res.get('error', 'unknown')}"
    )
    record("find_similar_claims", 3, started_at, t0, bool(sim_res.get("ready")), sim_summary)
    plan.append({"step": "find_similar_claims", "decision": "run", "reason": "Case-based evidence from training-only labelled claims."})

    # Tool 6: compare_models (explicit agreement/disagreement check)
    started_at, t0 = _utc_now(), time.perf_counter()
    signals: Dict[str, Optional[float]] = {
        "Baseline_ML_29": base_ml_pct,
        "Intake_ML_28_NoCluster": intake_ml_pct,
        "PyTorch_DL_29": supervised_dl_pct,
        "Intake_DL_28_NoCluster": intake_dl_pct,
        "Deterministic_Rules": rules_res["rule_risk_score_pct"],
        "Historical_KNN_Rate": sim_res.get("neighbor_fraud_rate_pct") if sim_res.get("ready") else None,
    }
    measured = {k: v for k, v in signals.items() if v is not None and np.isfinite(v) and 0 <= v <= 100}
    votes_fraud = [k for k, v in measured.items() if v >= 50.0]
    disagreement_notes: List[str] = []
    if base_ml_pct is not None and intake_ml_pct is not None and (base_ml_pct >= 50.0) != (intake_ml_pct >= 50.0):
        disagreement_notes.append(
            f"Baseline-29 ML ({base_ml_pct:.1f}%) and Cluster-Free Intake-28 ML ({intake_ml_pct:.1f}%) disagree. The feature sets and fitted models both differ."
        )
    if base_ml_pct is not None and supervised_dl_pct is not None and (base_ml_pct >= 50.0) != (supervised_dl_pct >= 50.0):
        disagreement_notes.append(
            f"Classical ML ({base_ml_pct:.1f}%) diverges from PyTorch DL mean ({supervised_dl_pct:.1f}%)."
        )
    if base_ml_pct is not None and base_ml_pct >= 50.0 and sim_res.get("ready") and sim_res.get("neighbor_fraud_count", 0) <= 1:
        disagreement_notes.append(
            f"Model risk elevated despite only {sim_res.get('neighbor_fraud_count')}/5 similar historical fraud neighbors."
        )
    spread_pct = round(max(measured.values()) - min(measured.values()), 1) if measured else 0.0
    comp_summary = (
        f"{len(votes_fraud)}/{len(measured)} signals >=50% Fraud (spread={spread_pct} pts). "
        + ("Disagreement detected: " + " ".join(disagreement_notes) if disagreement_notes else "All core supervised signals concordant.")
    )
    record("compare_models", 3, started_at, t0, True, comp_summary)
    plan.append({"step": "compare_models", "decision": "run", "reason": "Check whether the evidence sources agree."})

    # Tool 7: get_explanations
    started_at, t0 = _utc_now(), time.perf_counter()
    top_risks = (xai_explanation or {}).get("top_risk_factors", [])[:3]
    top_safeties = (xai_explanation or {}).get("top_protective_factors", [])[:2]
    xai_summary = (
        "Top upward drivers: " + ", ".join(f"{r['feature']} ({r['impact_score']:+.3f})" for r in top_risks)
        if top_risks
        else ("No major positive risk attributions." if xai_explanation else "XAI attribution was not supplied for this run.")
    )
    record("get_explanations", 4, started_at, t0, bool(xai_explanation), xai_summary)
    plan.append({"step": "get_explanations", "decision": "run", "reason": "Attach feature-level reasons for the reviewer."})

    # Weighted evidence-grounded agentic score (renormalised over measured signals)
    fusion = fuse_agentic_signals(signals)
    fused_pct = fusion["fused_pct"] if fusion["fused_pct"] is not None else 50.0
    agentic_verdict = "Fraud" if fused_pct >= 50.0 else "Legitimate"

    # Reflection: decide whether a deep-dive tool is needed.
    borderline = 35.0 <= fused_pct <= 65.0
    needs_deep_dive = borderline or bool(disagreement_notes) or spread_pct >= 40.0
    deep_dive: Optional[Dict[str, Any]] = None
    if needs_deep_dive:
        why = []
        if borderline:
            why.append(f"fused score {fused_pct:.1f}% is borderline (35-65%)")
        if disagreement_notes:
            why.append(f"{len(disagreement_notes)} model disagreement(s)")
        if spread_pct >= 40.0:
            why.append(f"signal spread {spread_pct} pts >= 40")
        plan.append({"step": "counterfactual_amount_check", "decision": "run",
                     "reason": "Reflection triggered a deep-dive: " + "; ".join(why) + "."})
        started_at, t0 = _utc_now(), time.perf_counter()
        try:
            deep_dive = run_counterfactual_amount_check(claim_dict, intake_suite)
        except (OSError, ValueError, RuntimeError):
            logger.exception("Agent K peer-amount rescore failed")
            deep_dive = {"ready": False, "reason": "Peer-amount rescore could not complete"}
        cf_summary = (
            f"At the {deep_dive['peer_group']} training median {format_model_money(deep_dive['peer_median_amount'])} "
            f"(submitted {format_model_money(deep_dive['submitted_amount'])}) intake-28 tree risk moves "
            f"{deep_dive['original_intake_tree_pct']:.1f}% -> {deep_dive['counterfactual_intake_tree_pct']:.1f}% "
            f"({deep_dive['delta_pct_points']:+.1f} pts). {deep_dive['interpretation']}"
            if deep_dive.get("ready") else f"Counterfactual skipped: {deep_dive.get('reason')}"
        )
        record("counterfactual_amount_check", 5, started_at, t0, bool(deep_dive.get("ready")), cf_summary)
    else:
        plan.append({"step": "counterfactual_amount_check", "decision": "skip",
                     "reason": f"Evidence is consistent (fused {fused_pct:.1f}%, spread {spread_pct} pts); no deep-dive needed."})

    # Review routing: a recommendation for a human, never an automatic action.
    supervised_available = sum(name in measured for name in ('Baseline_ML_29', 'Intake_ML_28_NoCluster', 'PyTorch_DL_29'))
    if supervised_available < 2:
        review_route = "MANUAL_REVIEW"
        review_reason = f"Only {supervised_available} supervised signal(s) were measured. The routing policy requires at least two for a routine or SIU recommendation."
    elif fused_pct >= 70.0 and len(votes_fraud) >= max(1, len(measured) - 1):
        review_route = "ESCALATE_TO_SIU"
        review_reason = f"Fused score {fused_pct:.1f}% met the escalation threshold, with {len(votes_fraud)} of {len(measured)} signals flagging risk."
    elif agentic_verdict == "Fraud" or needs_deep_dive:
        review_route = "MANUAL_REVIEW"
        review_reason = ("Borderline or conflicting signals triggered a closer look at the claim."
                         if needs_deep_dive else "The score flagged risk with insufficient agreement for escalation.")
    else:
        review_route = "ROUTINE_REVIEW"
        review_reason = "Measured signals supported routine review without triggering a closer look."
    plan.append({"step": "review_route", "decision": review_route, "reason": review_reason})

    checks = []
    missing_tools = [t["tool"] for t in tool_trace if t["status"] != "SUCCESS"]
    if missing_tools:
        checks.append({"source": "Evidence coverage", "action": "Recover the unavailable evidence: "
                       + ", ".join(tool.replace("_", " ") for tool in missing_tools) + "."})
    if disagreement_notes:
        checks.append({"source": "Model disagreement",
                       "action": "Check the input values and compare the models' evidence before recording a referral."})
    if deep_dive and deep_dive.get("amount_driven"):
        checks.append({"source": "Peer-amount rescore",
                       "action": "Reconcile the billed amount against the itemized statement and comparable encounters."})
    actions = {}
    for rule in sorted(rules_res["triggered_rules"], key=lambda item: ("HIGH", "MEDIUM", "LOW").index(item["severity"])):
        if action := RULE_REVIEW_ACTIONS.get(rule["rule_id"]):
            actions.setdefault(action, []).append(rule["rule_id"])
    checks.extend({"source": ", ".join(rule_ids), "action": action} for action, rule_ids in actions.items())
    if not checks:
        checks.append({"source": "Claim intake", "action": "Verify the submitted details during routine review."})

    # Backwards-compatible 4-stage chain-of-custody timeline for UI + DB
    stage_time = {t["tool"]: t["started_at"] for t in tool_trace}
    audit_trail = [
        {
            "stage": 1,
            "agent": "Stage 1: Ingestion & Details Tool",
            "role": "get_claim_details + intake normalization",
            "verdict": "VERIFIED",
            "findings": details_summary,
            "timestamp": stage_time.get("get_claim_details"),
        },
        {
            "stage": 2,
            "agent": "Stage 2: Policy Rules & Dual-Regime ML/DL",
            "role": "run_ml_predictions + run_dl_predictions + run_fraud_rules",
            "verdict": "FLAGGED_FOR_AUDIT" if rules_res["triggered_count"] > 0 else "COMPLIANT",
            "findings": f"{rule_summary} | Intake-28 ML="
                        + (f"{intake_ml_pct:.1f}%" if intake_ml_pct is not None else "unavailable"),
            "timestamp": stage_time.get("run_ml_predictions"),
        },
        {
            "stage": 3,
            "agent": "Stage 3: KNN Similarity & Divergence Critic",
            "role": "find_similar_claims + compare_models"
                    + (" + counterfactual_amount_check" if deep_dive is not None else ""),
            "verdict": f"Score: {fused_pct:.1f}% ({agentic_verdict})",
            "findings": f"{sim_summary} {comp_summary}",
            "timestamp": stage_time.get("find_similar_claims"),
        },
        {
            "stage": 4,
            "agent": "Stage 4: XAI & Evidentiary Chain-of-Custody",
            "role": "get_explanations + SIU package synthesis",
            "verdict": "COMPLETE",
            "findings": f"{xai_summary} Final Agentic Consensus: {agentic_verdict} ({fused_pct:.1f}%). Route: {review_route}. {review_reason}",
            "timestamp": stage_time.get("get_explanations"),
        },
    ]

    def pct(value: Optional[float]) -> str:
        return f"{value:.1f}%" if value is not None else "unavailable"

    quantitative_evidence = [
        f"Baseline-29 ML Consensus: {pct(base_ml_pct)} | Cluster-Free Intake-28 Tree Consensus: {pct(intake_ml_pct)}",
        f"PyTorch DL Supervised Mean: {pct(supervised_dl_pct)} | Intake-28 DL Mean: {pct(intake_dl_pct)}",
        f"Autoencoder anomaly score: {pct(ae_p * 100 if ae_p is not None else None)} (normalized reconstruction error)",
        (f"Training-only K-NN match rate: {sim_res['neighbor_fraud_count']}/{sim_res['k']} similar claims labeled fraud ({sim_res['neighbor_fraud_rate_pct']}%)"
         if sim_res.get("ready") else "Training-only K-NN evidence unavailable"),
        f"Triggered Deterministic Policy Rules: {rules_res['triggered_count']} (Rule Risk {rules_res['rule_risk_score_pct']}%)",
    ]
    if deep_dive and deep_dive.get("ready"):
        quantitative_evidence.append(
            f"Counterfactual at peer-median amount: {deep_dive['counterfactual_intake_tree_pct']:.1f}% "
            f"({deep_dive['delta_pct_points']:+.1f} pts vs submitted)")
    if fusion["missing_signals"]:
        quantitative_evidence.append("Excluded (not measured this run): " + ", ".join(fusion["missing_signals"]))

    tool_count = len(tool_trace)
    narrative_synthesis = (
        f"Across {tool_count} inspection tools, the claim exhibits an evidence-fused risk score of {fused_pct:.1f}% ({agentic_verdict}). "
        + (disagreement_notes[0] + " " if disagreement_notes else
           ("No disagreement detected among the compared supervised signals. " if supervised_available >= 2 else
            "Too few supervised signals for a supported agreement check. "))
        + (f"Triggered policy audit flag(s): {rules_res['triggered_rules'][0]['detail']} " if rules_res["triggered_rules"] else "No clinical policy rule violations triggered. ")
        + (deep_dive["interpretation"] + " " if deep_dive and deep_dive.get("ready") else "")
        + f"Recommended route: {review_route.replace('_', ' ').lower()} by a human reviewer."
    )

    return {
        "framework": f"Approach 3: {tool_count}-Tool Agentic Investigation & Consensus Graph",
        "agentic_risk_pct": fused_pct,
        "agentic_verdict": agentic_verdict,
        "deliberation_status": "CONCLUDED_WITH_DEEP_DIVE" if deep_dive is not None else "CONCLUDED",
        "review_route": review_route,
        "review_reason": review_reason,
        "review_checks": checks,
        "plan": plan,
        "audit_trail": audit_trail,
        "agent_tools": tool_trace,
        "policy_rules": rules_res,
        "similar_claims": sim_res,
        "counterfactual": deep_dive,
        "model_comparison": {
            "signals": signals,
            "fraud_votes_count": len(votes_fraud),
            "total_signals": len(measured),
            "spread_pct": spread_pct,
            "disagreement_notes": disagreement_notes,
            "fusion_weights_used": fusion["weights_used"],
            "missing_signals": fusion["missing_signals"],
        },
        "evidence_vs_narrative": {
            "observed_quantitative_evidence": quantitative_evidence,
            "investigative_narrative": narrative_synthesis,
            "top_protective_factors": top_safeties,
        },
    }


@lru_cache(maxsize=1)
def get_dl_laboratory_summary() -> Dict[str, Any]:
    """Load complete verified metrics & training curves from Approch-2-DL."""
    models = []
    specs = [
        ("CNN1D", "cnn1d_metrics.json", "1D Convolutional (Conv1D 1->8->16)", 15345),
        ("TabTransformer", "tabtransformer_metrics.json", "Multi-Head Self-Attention (d=32, 4h)", 84993),
        ("MLP", "mlp_metrics.json", "3-Layer Dense Feedforward (29->64->32->1)", 4033),
        ("ResidualMLP", "residualmlp_metrics.json", "Skip-Connected Residual Network", 18625),
        ("Autoencoder", "autoencoder_metrics.json", "Unsupervised Reconstruction (29->32->10->32->29)", 2599),
    ]
    for m_name, fn, arch, params in specs:
        p = DL_ROOT / "results" / fn
        entry = {"model": m_name, "architecture": arch, "parameters": params, "available": p.exists()}
        if p.exists():
            raw = json.loads(p.read_text(encoding="utf-8"))
            test_m = (raw.get("metrics") or {}).get("test") or {}
            entry["best_epoch"] = raw.get("best_epoch")
            entry["calibrated"] = bool(raw.get("score_is_calibrated", m_name != "Autoencoder"))
            entry["threshold"] = test_m.get("threshold") or raw.get("threshold") or (0.1286 if m_name == "Autoencoder" else 0.5)
            entry["accuracy"] = round(_safe_float(test_m.get("accuracy")) * 100.0, 2)
            entry["precision"] = round(_safe_float(test_m.get("precision")) * 100.0, 2)
            entry["recall"] = round(_safe_float(test_m.get("recall")) * 100.0, 2)
            entry["f1"] = round(_safe_float(test_m.get("f1")), 4)
            entry["roc_auc"] = round(_safe_float(test_m.get("roc_auc")), 4)
            entry["pr_auc"] = round(_safe_float(test_m.get("pr_auc")), 4)
        models.append(entry)

    hist_path = DL_ROOT / "logs" / "training_history.json"
    history = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else []
    eval_plots = sorted([f.name for f in (DL_ROOT / "evaluation").glob("*.png")]) if (DL_ROOT / "evaluation").exists() else []
    return {
        "framework": "Approach 2: Tabular Deep Learning Laboratory (PyTorch)",
        "dataset_contract": "29-feature leakage-controlled split (Train=3,150, Val=675, Test=675)",
        "models": models,
        "mlp_training_history": history,
        "diagnostic_plots": eval_plots,
    }


@lru_cache(maxsize=1)
def get_four_regime_matrix() -> Dict[str, Any]:
    """Load the complete 32-row 4-Regime Experiment Matrix from submission/results/metrics.csv."""
    csv_path = SUBMISSION_DIR / "results" / "metrics.csv"
    sel_path = SUBMISSION_DIR / "results" / "selection.json"
    if not csv_path.exists():
        return {"rows": [], "selection": {}}
    df = pd.read_csv(csv_path)
    sub = df[(df["split"] == "test") & (df["policy"] == "validation_f1")].copy()
    rows = []
    for _, r in sub.iterrows():
        rows.append({
            "scenario": str(r["scenario"]),
            "model": str(r["model"]),
            "approach": f"Approach {int(r['approach'])} ({'Classical ML' if int(r['approach']) == 1 else 'PyTorch DL'})",
            "accuracy_pct": round(float(r["accuracy"]) * 100.0, 2),
            "precision_pct": round(float(r["precision"]) * 100.0, 2),
            "recall_pct": round(float(r["recall"]) * 100.0, 2),
            "f1": round(float(r["f1"]), 4),
            "roc_auc": round(float(r["roc_auc"]), 4),
            "pr_auc": round(float(r["ap"]), 4),
            "fp": int(r["fp"]),
            "fn": int(r["fn"]),
            "tp": int(r["tp"]),
            "tn": int(r["tn"]),
            "threshold": round(float(r["threshold"]), 4),
        })
    selection = json.loads(sel_path.read_text(encoding="utf-8")) if sel_path.exists() else {}
    return {"count": len(rows), "rows": rows, "selection": selection}


DOC_CATALOG_ITEMS: List[Dict[str, str]] = [
    {"key": "documentation_hub", "title": "Unified Documentation Hub", "category": "Platform Docs", "path": "documentation/README.md"},
    {"key": "file_index", "title": "Master Per-File Reference Index", "category": "Engineering Docs", "path": "documentation/file_reference/00_FILE_INDEX.md"},
    {"key": "project_statement", "title": "Project Statement PDF", "category": "Specification", "path": "Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf"},
    {"key": "lld_spec", "title": "Low-Level Technical Specification (DOCX)", "category": "Specification", "path": "Mini_Project_2_Full_Low_Level_Technical_Specification.docx"},
    {"key": "project_progress", "title": "Project Progress & Benchmarks", "category": "Project Status", "path": "documentation/modules/root/PROJECT_PROGRESS.md"},
    {"key": "decisions", "title": "Architecture Decisions Log", "category": "Project Status", "path": "DECISIONS.md"},
    {"key": "root_readme", "title": "Platform Root Overview", "category": "Platform Docs", "path": "README.md"},
    {"key": "approach1_readme", "title": "Approach 1: Classical ML & Decision Model", "category": "Approach 1", "path": "Approch-1/README.md"},
    {"key": "approach2_readme", "title": "Approach 2: PyTorch Deep Learning", "category": "Approach 2", "path": "Approch-2-DL/README.md"},
    {"key": "approach3_readme", "title": "Approach 3: Agentic AI Service", "category": "Approach 3", "path": "Approach-3-Agentic-AI/README.md"},
    {"key": "arch_doc", "title": "01 System Architecture", "category": "Engineering Docs", "path": "documentation/guides/01_SYSTEM_ARCHITECTURE.md"},
    {"key": "dataset_doc", "title": "02 Dataset & Feature Engineering", "category": "Engineering Docs", "path": "documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md"},
    {"key": "sub_readme", "title": "4-Regime Experiment Laboratory", "category": "Experiments", "path": "submission/README.md"},
    {"key": "ieee_md", "title": "IEEE Research Manuscript (Markdown)", "category": "Publication", "path": "documentation/modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md"},
]


def get_documentation_catalog() -> List[Dict[str, Any]]:
    """Return available documentation items with file existence and size metadata."""
    out = []
    for item in DOC_CATALOG_ITEMS:
        p = PROJECT_ROOT / item["path"]
        out.append({
            **item,
            "exists": p.exists(),
            "size_kb": round(p.stat().st_size / 1024.0, 1) if p.exists() else 0.0,
        })
    return out


def read_documentation_item(doc_key: str, max_chars: int = 18000) -> Dict[str, Any]:
    """Read a documentation artifact (MD, PDF, or DOCX) safely for unified website viewing."""
    item = next((x for x in DOC_CATALOG_ITEMS if x["key"] == doc_key), None)
    if not item:
        raise ValueError(f"Unknown documentation key: {doc_key}")
    p = PROJECT_ROOT / item["path"]
    if not p.exists():
        raise FileNotFoundError(f"Documentation file missing: {item['path']}")

    ext = p.suffix.lower()
    content = ""
    if ext == ".pdf":
        from .pdf_runtime import execute
        content = execute('text',str(p),max_chars+1)
    elif ext == ".docx":
        import docx
        dx = docx.Document(p)
        lines = []
        for par in dx.paragraphs:
            t = par.text.strip()
            if not t:
                continue
            if par.style and "Heading" in par.style.name:
                lines.append(f"\n## {t}")
            else:
                lines.append(t)
            if sum(len(x) for x in lines) > max_chars:
                break
        content = "\n".join(lines)
    else:
        content = p.read_text(encoding="utf-8", errors="ignore")

    truncated = len(content) > max_chars
    return {
        "key": item["key"],
        "title": item["title"],
        "category": item["category"],
        "path": item["path"],
        "truncated": truncated,
        "content": content[:max_chars] + ("\n\n...[truncated for web viewer]..." if truncated else ""),
    }
