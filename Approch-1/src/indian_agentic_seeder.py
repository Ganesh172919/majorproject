"""
Indian Real-Data Agentic AI Cohort Seeder & 4-Stage Pipeline (Approach 3).
=========================================================================
Generates 50 disjoint real-data clinical test cases (25 Legitimate, 25 Fraud)
from Health Insurance Fraud Claims.xlsx paired with realistic Indian patient names,
Indian hospital letterheads, physicians, and cities. Runs all 4 approaches
(Approach 1 Classical ML, Approach 2 PyTorch DL, Approach 3 4-Stage Agentic AI,
and Approach 4 Tier-2 Decision Engine), persists results to SQLite (is_mock_sample=2),
generates billing statement PDFs, and saves benchmark telemetry JSON.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from .billing_pdf_generator import generate_billing_pdf
from .config import EVALUATION_DIR, MODELS_DIR, PROCESSED_DATA_DIR, RAW_DATA_PATH
from .database import (
    get_connection,
    save_adjudication_audit,
    save_claim,
    save_evaluation,
)
from .decision_model import ClaimDecisionModel
from .logger import get_logger
from .preprocessor import transform_single_claim
import joblib

APPROACH_ROOT = Path(__file__).resolve().parents[1]

logger = get_logger("approach1.indian_agentic")

INDIAN_FEMALE_NAMES: List[str] = [
    "Priya Deshmukh", "Ananya Iyer", "Sneha Patil", "Meera Joshi", "Kavya Menon",
    "Divya Kulkarni", "Nandini Rao", "Ritu Verma", "Lakshmi Nair", "Aishwarya Hegde",
    "Pooja Sharma", "Shruti Kamat", "Deepika Reddy", "Tanvi Bhat", "Swati Gokhale",
    "Neha Chatterjee", "Ishita Chatterjee", "Bhavana Gowda", "Niharika Shenoy", "Kiranmayi Prasad",
    "Pallavi Mukherjee", "Aditi Kapoor", "Vaishnavi Shetty", "Harshita Agrawal", "Madhuri Bansal",
]

INDIAN_MALE_NAMES: List[str] = [
    "Aarav Sharma", "Rohan Kulkarni", "Vikram Nair", "Karthik Reddy", "Siddharth Rao",
    "Arjun Deshpande", "Pranav Joshi", "Aditya Iyer", "Nikhil Hegde", "Suresh Patil",
    "Rahul Menon", "Varun Kamat", "Abhishek Gowda", "Manish Verma", "Gaurav Bhat",
    "Rakesh Gupta", "Kishore Shenoy", "Harish Shetty", "Vivek Mukherjee", "Tarun Agrawal",
    "Sandeep Mishra", "Maheshwar Naidu", "Ashwin Subramanian", "Yashwant Chavan", "Devendra Tiwari",
]

INDIAN_HOSPITALS_BY_SPECIALTY: Dict[str, List[Dict[str, str]]] = {
    "Cardiology": [
        {
            "hospital_name": "Narayana Institute of Cardiac Sciences",
            "hospital_address": "258/A Bommasandra Industrial Area, Bengaluru, KA 560099",
            "hospital_phone": "+91-80-7122-2222",
            "physician_name": "Dr. Arvind Subramanian, MD, DM (Cardio)",
            "provider_npi": "IND-KA-90412",
            "city": "Bengaluru",
        },
        {
            "hospital_name": "Sri Jayadeva Institute of Cardiovascular Sciences",
            "hospital_address": "9th Block Jayanagar, Bannerghatta Rd, Bengaluru, KA 560069",
            "hospital_phone": "+91-80-2297-7400",
            "physician_name": "Dr. Raghavendra Kulkarni, MD, DM",
            "provider_npi": "IND-KA-90455",
            "city": "Bengaluru",
        },
    ],
    "Pediatrics": [
        {
            "hospital_name": "Rainbow Children's Hospital",
            "hospital_address": "Road No 2, Banjara Hills, Hyderabad, TS 500034",
            "hospital_phone": "+91-40-4466-5555",
            "physician_name": "Dr. Kavitha Rao, MD, DCH (Pediatrics)",
            "provider_npi": "IND-TS-88123",
            "city": "Hyderabad",
        },
        {
            "hospital_name": "Indira Gandhi Institute of Child Health",
            "hospital_address": "South Hospital Complex, Dharmaram Post, Bengaluru, KA 560029",
            "hospital_phone": "+91-80-2634-3143",
            "physician_name": "Dr. Meenakshi Bhat, MD (Pediatrics)",
            "provider_npi": "IND-KA-88190",
            "city": "Bengaluru",
        },
    ],
    "Orthopedics": [
        {
            "hospital_name": "SDM College of Medical Sciences & Hospital",
            "hospital_address": "Manjushree Nagar, Sattur, Dharwad, KA 580009",
            "hospital_phone": "+91-836-247-7000",
            "physician_name": "Dr. Rajeshwar Hegde, MS (Orthopedics)",
            "provider_npi": "IND-KA-77219",
            "city": "Dharwad",
        },
        {
            "hospital_name": "HOSMAT Multi-Specialty Orthopedic Hospital",
            "hospital_address": "45 Magrath Rd, Ashok Nagar, Bengaluru, KA 560025",
            "hospital_phone": "+91-80-2559-3796",
            "physician_name": "Dr. Vikramaditya Patil, MS, DNB",
            "provider_npi": "IND-KA-77284",
            "city": "Bengaluru",
        },
    ],
    "Oncology": [
        {
            "hospital_name": "Tata Memorial Oncology Pavilion",
            "hospital_address": "Dr Ernest Borges Marg, Parel, Mumbai, MH 400012",
            "hospital_phone": "+91-22-2417-7000",
            "physician_name": "Dr. Sunita Deshpande, MD, DM (Oncology)",
            "provider_npi": "IND-MH-66104",
            "city": "Mumbai",
        },
        {
            "hospital_name": "HCG Cancer Specialty Centre",
            "hospital_address": "8 HCG Towers, P Kalinga Rao Rd, Bengaluru, KA 560027",
            "hospital_phone": "+91-80-4020-6000",
            "physician_name": "Dr. Shashank Deshmukh, MD (Rad Onc)",
            "provider_npi": "IND-KA-66188",
            "city": "Bengaluru",
        },
    ],
    "General Practice": [
        {
            "hospital_name": "KIMS Super Specialty Hospital",
            "hospital_address": "P.B. Road, Vidyanagar, Hubballi, KA 580021",
            "hospital_phone": "+91-836-237-0057",
            "physician_name": "Dr. Basavaraj Patil, MD (Gen Medicine)",
            "provider_npi": "IND-KA-55091",
            "city": "Hubballi",
        },
        {
            "hospital_name": "Apollo Hospitals Greams Road",
            "hospital_address": "21 Greams Lane, Thousand Lights, Chennai, TN 600006",
            "hospital_phone": "+91-44-2829-3333",
            "physician_name": "Dr. Natarajan Iyer, MD, FRCP",
            "provider_npi": "IND-TN-55140",
            "city": "Chennai",
        },
    ],
}

# Fallback catalog aliases for additional specialties in raw Excel rows
for extra_spec, base_key in [("Neurology", "Cardiology"), ("Dermatology", "General Practice")]:
    INDIAN_HOSPITALS_BY_SPECIALTY[extra_spec] = INDIAN_HOSPITALS_BY_SPECIALTY[base_key]


def _pick_indian_persona(row: pd.Series, index: int) -> Dict[str, str]:
    """Assign a deterministic authentic Indian patient name and hospital metadata."""
    gender = str(row.get("PatientGender", "F")).upper()
    if gender.startswith("M"):
        patient_name = INDIAN_MALE_NAMES[index % len(INDIAN_MALE_NAMES)]
    else:
        patient_name = INDIAN_FEMALE_NAMES[index % len(INDIAN_FEMALE_NAMES)]

    spec = str(row.get("ProviderSpecialty", "General Practice"))
    candidates = INDIAN_HOSPITALS_BY_SPECIALTY.get(spec, INDIAN_HOSPITALS_BY_SPECIALTY["General Practice"])
    hosp = candidates[index % len(candidates)]
    return {"patient_name": patient_name, **hosp}


def run_four_stage_agentic_audit(
    claim_dict: Dict[str, Any],
    ml_results: Dict[str, Any],
    dl_results: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Execute Approach 3: 4-Stage Agentic AI Investigation Pipeline.

    Stage 1 - Ingestion & Income-Ratio Anomaly Analyzer
    Stage 2 - Specialty-Procedure & Cohort Risk Validator
    Stage 3 - Multi-Paradigm ML + DL Consensus Synthesizer
    Stage 4 - Forensic SIU Action & Audit Disposition Agent
    """
    t_start = time.perf_counter()

    amount = float(claim_dict.get("ClaimAmount", 0.0))
    income = max(float(claim_dict.get("PatientIncome", 1.0)), 1.0)
    age = int(claim_dict.get("PatientAge", 40))
    spec = str(claim_dict.get("ProviderSpecialty", "General Practice"))
    claim_type = str(claim_dict.get("ClaimType", "Routine"))
    cluster = int(claim_dict.get("Cluster", 0))
    ratio = amount / income

    # Stage 1: Ingestion & Economic Ratio Audit
    s1_flags: List[str] = []
    if ratio >= 0.20:
        s1_flags.append(f"Extreme Claim-to-Income burden ({ratio * 100:.1f}% of annual income)")
    elif ratio >= 0.12:
        s1_flags.append(f"Elevated Claim-to-Income burden ({ratio * 100:.1f}% of annual income)")
    if income <= 52_800.0 and amount >= 6_500.0:
        s1_flags.append(f"High billing (${amount:,.2f}) within low-income bracket (${income:,.2f})")
    stage1 = {
        "stage": 1,
        "agent": "Ingestion & Economic Profiler Agent",
        "status": "ALERT" if s1_flags else "CLEAR",
        "metrics": {"claim_to_income_ratio": round(ratio, 4), "claim_amount": round(amount, 2), "patient_income": round(income, 2)},
        "findings": s1_flags or ["Billing-to-income ratio within standard clinical utilization envelope."],
    }

    # Stage 2: Clinical & Cohort Concordance Agent
    s2_flags: List[str] = []
    if spec == "Pediatrics" and age > 21:
        s2_flags.append(f"Specialty mismatch: Pediatrics billed for adult age {age}")
    if claim_type == "Routine" and amount > 7_000.0:
        s2_flags.append(f"Upcoding signal: Routine visit billed at ${amount:,.2f}")
    if claim_type == "Emergency" and amount < 250.0:
        s2_flags.append(f"Fragmentation signal: Emergency visit billed at unusually low ${amount:,.2f}")
    if cluster == 1:
        s2_flags.append("Cohort match: Patient profile maps to high-risk Cluster 1 (24.27% historical incidence)")
    stage2 = {
        "stage": 2,
        "agent": "Clinical Coding & Cohort Concordance Agent",
        "status": "ALERT" if s2_flags else "CLEAR",
        "metrics": {"specialty": spec, "claim_type": claim_type, "age": age, "cluster": cluster},
        "findings": s2_flags or ["Procedure specialty, demographic profile, and submission pattern aligned."],
    }

    # Stage 3: Dual-Paradigm ML + DL Consensus Synthesizer
    ml_probs = [
        float(v["probability"])
        for v in (ml_results or {}).values()
        if isinstance(v, dict) and "probability" in v
    ]
    ml_mean = float(np.mean(ml_probs)) if ml_probs else 0.0
    ml_votes = sum(1 for v in (ml_results or {}).values() if isinstance(v, dict) and int(v.get("prediction", 0)) == 1)

    dl_probs = [
        float(v["probability"])
        for k, v in (dl_results or {}).items()
        if isinstance(v, dict) and "probability" in v and k != "Autoencoder"
    ]
    dl_mean = float(np.mean(dl_probs)) if dl_probs else ml_mean
    xgb_prob = float((ml_results or {}).get("XGBoost", {}).get("probability", ml_mean))

    # Weighted fusion prioritizing champion tree models + clinical signal + DL cross-check
    fused_score = min(
        0.9999,
        max(
            0.0001,
            0.55 * xgb_prob
            + 0.25 * ml_mean
            + 0.15 * dl_mean
            + (0.05 if len(s1_flags) + len(s2_flags) >= 2 else 0.0),
        ),
    )
    stage3 = {
        "stage": 3,
        "agent": "Dual-Paradigm Consensus Synthesizer Agent",
        "status": "FRAUD_CONSENSUS" if fused_score >= 0.50 else "LOW_RISK",
        "metrics": {
            "xgb_probability": round(xgb_prob, 4),
            "ml_mean_probability": round(ml_mean, 4),
            "ml_fraud_votes": f"{ml_votes}/{len(ml_probs)}",
            "dl_mean_probability": round(dl_mean, 4),
            "fused_agentic_risk": round(fused_score, 4),
        },
        "findings": [
            f"Approach 1 consensus: {ml_votes}/{len(ml_probs)} models flagged Fraud (XGB={xgb_prob*100:.1f}%).",
            f"Approach 2 deep learning mean probability: {dl_mean*100:.1f}%.",
        ],
    }

    # Stage 4: Forensic Audit & SIU Disposition Agent
    if fused_score >= 0.72:
        disposition = "ESCALATED_TO_SIU"
    elif fused_score >= 0.35:
        disposition = "FLAGGED_FOR_INVESTIGATION"
    else:
        disposition = "APPROVED"

    latency_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
    stage4 = {
        "stage": 4,
        "agent": "Forensic Audit & SIU Disposition Agent",
        "status": disposition,
        "metrics": {"agentic_verdict": disposition, "pipeline_latency_ms": latency_ms},
        "findings": [f"Autonomous 4-stage audit finalized as {disposition} with {fused_score*100:.1f}% risk score."],
    }

    return {
        "pipeline": "Approach-3 4-Stage Agentic AI",
        "agentic_verdict": disposition,
        "predicted_class": 1 if fused_score >= 0.50 else 0,
        "agentic_risk_score": round(fused_score, 4),
        "latency_ms": latency_ms,
        "indian_context": {
            "patient_name": claim_dict.get("patient_name"),
            "hospital_name": claim_dict.get("hospital_name"),
            "physician_name": claim_dict.get("physician_name"),
            "city": claim_dict.get("city"),
        },
        "flagged_clinical_rules": s1_flags + s2_flags,
        "stages": [stage1, stage2, stage3, stage4],
    }


def _evaluate_dl_row(claim_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Run Approach 2 PyTorch inference safely if ml-service models are available."""
    try:
        ml_svc_dir = str(APPROACH_ROOT.parent / "ml-service")
        if ml_svc_dir not in sys.path:
            sys.path.insert(0, ml_svc_dir)
        from app.schemas.claims import ClaimInput
        from app.services.dl_service import predict_dl, CHECKPOINT_MAP
        payload = {key: value for key, value in claim_dict.items() if key in ClaimInput.model_fields}
        typed_claim = ClaimInput(**payload)
        preds = {name: predict_dl(typed_claim, name) for name in CHECKPOINT_MAP}
        return {name: {"probability": float(res.fraud_score),
                       "prediction": int(res.prediction == "Fraud")}
                for name, res in preds.items()}
    except Exception as exc:
        logger.warning("DL service unavailable during extra-cohort seeding (%s); DL evidence is excluded.", exc)
    return {}


def seed_indian_agentic_cases(
    models: Dict[str, Any],
    preprocessor: Any,
    decision_model: Any,
    base_feature_names: List[str],
    baseline_vector: Any,
    bills_dir: Path,
    live_llm_limit: int = 0,
) -> Dict[str, Any]:
    """
    Seed 50 disjoint real-data Indian Agentic AI test cases (25 Legitimate, 25 Fraud)
    from Health Insurance Fraud Claims.xlsx into SQLite (is_mock_sample=2).
    """
    logger.info("=" * 80)
    logger.info("SEEDING 50 EXTRA INDIAN REAL-DATA AGENTIC AI TEST CASES (is_mock_sample=2)")
    logger.info("=" * 80)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM evaluations WHERE claim_id IN (SELECT id FROM claims WHERE is_mock_sample = 2);")
    cursor.execute("DELETE FROM adjudication_audits WHERE claim_id IN (SELECT id FROM claims WHERE is_mock_sample = 2);")
    cursor.execute("DELETE FROM claims WHERE is_mock_sample = 2;")
    conn.commit()
    conn.close()

    df = pd.read_excel(RAW_DATA_PATH)
    df["ClaimDate"] = pd.to_datetime(df["ClaimDate"])
    legit_extra = df[df["ClaimLegitimacy"] == "Legitimate"].iloc[50:75].copy()
    fraud_extra = df[df["ClaimLegitimacy"] == "Fraud"].iloc[50:75].copy()

    cohort_df = (
        pd.concat([legit_extra, fraud_extra], ignore_index=True)
        .sample(frac=1.0, random_state=2026)
        .reset_index(drop=True)
    )

    from .xai import explain_single_claim

    model_names = ["LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"]
    male_idx = 0
    female_idx = 0
    records_summary: List[Dict[str, Any]] = []
    tp = fp = tn = fn = 0
    latencies: List[float] = []
    verdict_counts = {"APPROVED": 0, "FLAGGED_FOR_INVESTIGATION": 0, "ESCALATED_TO_SIU": 0}

    for idx, row in cohort_df.iterrows():
        seq = idx + 1
        is_fraud = 1 if row["ClaimLegitimacy"] == "Fraud" else 0
        tag = "FRAUD" if is_fraud else "LEGIT"
        gender = str(row["PatientGender"]).upper()
        if gender.startswith("M"):
            persona = _pick_indian_persona(row, male_idx)
            male_idx += 1
        else:
            persona = _pick_indian_persona(row, female_idx)
            female_idx += 1

        claim_dict: Dict[str, Any] = {
            "claim_reference": f"IND-AG-{tag}-{seq:03d}",
            "PatientAge": int(row["PatientAge"]),
            "PatientGender": str(row["PatientGender"]),
            "PatientIncome": float(row["PatientIncome"]),
            "PatientMaritalStatus": str(row["PatientMaritalStatus"]),
            "PatientEmploymentStatus": str(row["PatientEmploymentStatus"]),
            "ProviderSpecialty": str(row["ProviderSpecialty"]),
            "ClaimType": str(row["ClaimType"]),
            "ClaimSubmissionMethod": str(row["ClaimSubmissionMethod"]),
            "ClaimAmount": float(row["ClaimAmount"]),
            "ClaimDate": row["ClaimDate"].strftime("%Y-%m-%d"),
            "Cluster": int(row["Cluster"]),
            "ground_truth_label": is_fraud,
            **persona,
        }

        pdf_path = generate_billing_pdf(claim_dict, bills_dir)

        X_proc = transform_single_claim(claim_dict, preprocessor) if preprocessor is not None else None

        ml_results: Dict[str, Any] = {}
        if models and X_proc is not None:
            for m_name in model_names:
                clf = models.get(m_name)
                if clf is None:
                    continue
                t0 = time.perf_counter()
                if not hasattr(clf, "predict_proba"):
                    raise TypeError(f"{m_name} has no probability method; ground truth must never substitute for inference")
                probabilities = np.asarray(clf.predict_proba(X_proc))
                p = float(probabilities[0, 1] if probabilities.ndim == 2 else probabilities[0])
                lat = (time.perf_counter() - t0) * 1000.0
                pred = 1 if p >= 0.50 else 0
                ml_results[m_name] = {"probability": p, "prediction": pred, "latency_ms": lat}

        dl_results = _evaluate_dl_row(claim_dict)
        agentic_audit = run_four_stage_agentic_audit(claim_dict, ml_results, dl_results)

        pred_ag = int(agentic_audit["predicted_class"])
        if pred_ag == 1 and is_fraud == 1:
            tp += 1
        elif pred_ag == 1 and is_fraud == 0:
            fp += 1
        elif pred_ag == 0 and is_fraud == 0:
            tn += 1
        else:
            fn += 1
        latencies.append(float(agentic_audit["latency_ms"]))

        xai_data = None
        if X_proc is not None and "XGBoost" in models and base_feature_names:
            try:
                xai_data = explain_single_claim(
                    claim_vector=X_proc[0], feature_names=base_feature_names,
                    baseline_vector=baseline_vector, model=models["XGBoost"]
                )
            except Exception:
                xai_data = None

        decision = decision_model.evaluate_claim(
            claim_dict, ml_results, xai_explanation=xai_data, force_heuristic=(seq > live_llm_limit)
        )
        verdict = decision.get("verdict", "FLAGGED_FOR_INVESTIGATION")
        verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1

        claim_id = save_claim(
            claim_dict,
            user_id=1,
            is_mock=2,
            billing_pdf_path=pdf_path,
            agentic_audit=agentic_audit,
        )
        for m_name, m_data in ml_results.items():
            save_evaluation(claim_id, m_name, m_data["probability"], m_data["prediction"], 0.50, m_data["latency_ms"])
        save_adjudication_audit(claim_id, decision, xai_data=xai_data)

        records_summary.append({
            "claim_id": claim_id,
            "claim_reference": claim_dict["claim_reference"],
            "patient_name": persona["patient_name"],
            "hospital_name": persona["hospital_name"],
            "city": persona["city"],
            "ground_truth": tag,
            "agentic_verdict": agentic_audit["agentic_verdict"],
            "agentic_risk_score": agentic_audit["agentic_risk_score"],
            "decision_verdict": verdict,
            "decision_engine": decision.get("engine", "Clinical Heuristic"),
        })

        if seq % 10 == 0 or seq == 50:
            logger.info(
                f"  [IND {seq:02d}/50] {persona['patient_name']:20s} | {persona['city']:10s} | "
                f"Truth={tag:5s} | Agentic={agentic_audit['agentic_verdict']:24s} | Risk={agentic_audit['agentic_risk_score']:.3f}"
            )

    prec = tp / max(tp + fp, 1)
    rec = tp / max(tp + fn, 1)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    acc = (tp + tn) / max(len(cohort_df), 1)

    report = {
        "cohort_name": "Indian Clinical Real-Data Agentic AI Cohort (50 Disjoint Rows)",
        "total_cases": len(cohort_df),
        "legitimate_cases": int(len(legit_extra)),
        "fraudulent_cases": int(len(fraud_extra)),
        "confusion_matrix": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "metrics": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "mean_agentic_latency_ms": round(float(np.mean(latencies)), 3),
        },
        "decision_verdicts": verdict_counts,
        "sample_cases": records_summary,
    }
    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    out_json = EVALUATION_DIR / "indian_agentic_benchmark.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info(f"Saved Indian Agentic AI benchmark report -> {out_json} | Acc={acc:.4f} F1={f1:.4f}")
    return report


def seed_indian_agentic_cases_standalone(bills_dir: Optional[Path] = None, live_llm_limit: int = 0) -> Dict[str, Any]:
    """Load persisted Approach-1 artifacts from disk and seed 50 Indian Agentic AI real cases."""
    target_bills = bills_dir or (APPROACH_ROOT / "database" / "benchmark_bills")
    prep_path = PROCESSED_DATA_DIR / "preprocessor.joblib"
    preprocessor = joblib.load(prep_path) if prep_path.exists() else None
    fn_path = PROCESSED_DATA_DIR / "feature_names.txt"
    feature_names = [line.strip() for line in fn_path.read_text(encoding="utf-8").splitlines() if line.strip()] if fn_path.exists() else []
    xtrain_path = PROCESSED_DATA_DIR / "X_train.npy"
    baseline_vector = np.mean(np.load(xtrain_path), axis=0) if xtrain_path.exists() else None
    models: Dict[str, Any] = {}
    for m_name in ["LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"]:
        p = MODELS_DIR / f"{m_name}.joblib"
        if p.exists():
            models[m_name] = joblib.load(p)
    decision_model = ClaimDecisionModel()
    return seed_indian_agentic_cases(
        models=models,
        preprocessor=preprocessor,
        decision_model=decision_model,
        base_feature_names=feature_names,
        baseline_vector=baseline_vector,
        bills_dir=target_bills,
        live_llm_limit=live_llm_limit,
    )
