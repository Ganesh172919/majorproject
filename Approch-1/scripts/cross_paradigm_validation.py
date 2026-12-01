"""Measured local validation across learned models, Agent K and decision rules.

Run from any directory with ``python <repo>/Approch-1/scripts/cross_paradigm_validation.py``.
The balanced 100-case demonstration is kept separate from the untouched 675-row
test partition. Neither cohort is a prospective clinical or external validation.
Ground-truth labels are used only after inference to compute metrics.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import shutil
from typing import Any

APPROACH_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APPROACH_ROOT.parent
for directory in (APPROACH_ROOT, PROJECT_ROOT / "ml-service"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import joblib
import numpy as np
import pandas as pd
from pydantic import ValidationError
from scipy.special import expit
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split
import torch

from app.schemas.claims import ClaimInput
from app.services.dl_service import CHECKPOINT_MAP, _load_model
from src.agentic_engine import (evaluate_intake_suite, get_historical_knn_index, get_intake_resources,
                               run_agentic_investigation)
from src.config import EVALUATION_DIR, MODELS_DIR, PROCESSED_DATA_DIR, RAW_DATA_PATH
from src.decision_model import ClaimDecisionModel, build_review_handoff
from src.preprocessor import transform_single_claim
from src.xai import explain_single_claim

ML_NAMES = ("LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP")
DL_NAMES = tuple(CHECKPOINT_MAP)
RAW_FIELDS = ("PatientAge", "PatientGender", "PatientIncome", "PatientMaritalStatus",
              "PatientEmploymentStatus", "ProviderSpecialty", "ClaimType",
              "ClaimSubmissionMethod", "ClaimAmount", "ClaimDate", "Cluster")


def intake_from_row(row: Any) -> dict[str, Any]:
    """Allowlist intake columns: outcome, IDs and audit flags cannot reach models."""
    value = {key: row[key] for key in RAW_FIELDS}
    value["ClaimDate"] = str(pd.to_datetime(value["ClaimDate"]).date())
    return ClaimInput(**value).model_dump(mode="json", include=set(RAW_FIELDS))


def core_benchmark_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Retain the existing empirical 50+50 cohort, not invented clinical diagnoses."""
    legitimate = df[df.ClaimLegitimacy == "Legitimate"].head(50)
    fraud = df[df.ClaimLegitimacy == "Fraud"].head(50)
    if len(legitimate) != 50 or len(fraud) != 50:
        raise ValueError("The workbook must contain at least 50 examples of each class")
    return pd.concat([legitimate, fraud]).sample(frac=1, random_state=42)


class MeasuredRuntime:
    """Load genuine artifacts once; missing artifacts abort instead of faking scores."""

    def __init__(self) -> None:
        torch.set_num_threads(2)
        self.preprocessor = joblib.load(PROCESSED_DATA_DIR / "preprocessor.joblib")
        self.ml = {name: joblib.load(MODELS_DIR / f"{name}.joblib") for name in ML_NAMES}
        # One-claim forest scoring is faster without dispatching 300 tiny tree
        # tasks through a multi-thread pool; fitted trees remain unchanged.
        self.ml["RandomForest"].set_params(n_jobs=1)
        intake_forest = get_intake_resources().get("ml_models", {}).get("RandomForest")
        if intake_forest is not None:
            intake_forest.set_params(n_jobs=1)
        self.dl = {name: _load_model(name)[0] for name in DL_NAMES}
        self.decision = ClaimDecisionModel()
        self.feature_names = (PROCESSED_DATA_DIR / "feature_names.txt").read_text(encoding="utf-8").splitlines()
        self.baseline = np.mean(np.load(PROCESSED_DATA_DIR / "X_train.npy"), axis=0)

    def predict_models(self, intake: dict[str, Any]) -> tuple[dict, dict]:
        features = transform_single_claim(intake, self.preprocessor)
        if features.shape != (1, 29) or not np.isfinite(features).all():
            raise ValueError(f"Invalid frozen feature matrix: {features.shape}")
        ml, dl = {}, {}
        for name, model in self.ml.items():
            start = time.perf_counter()
            if not hasattr(model, "predict_proba"):
                raise TypeError(f"{name} has no predict_proba; no synthetic fallback allowed")
            raw = np.asarray(model.predict_proba(features))
            score = float(raw[0, 1] if raw.ndim == 2 else raw[0])
            ml[name] = {"probability": score, "prediction": int(score >= .5),
                        "threshold": .5, "latency_ms": (time.perf_counter() - start) * 1000,
                        "score_type": "uncalibrated model score"}
        with torch.inference_mode():
            tensor = torch.from_numpy(features)
            for name, model in self.dl.items():
                start = time.perf_counter()
                extra: dict[str, Any] = {}
                if name == "Autoencoder":
                    error = float(model.reconstruction_error(tensor).item())
                    threshold = float(model.threshold)
                    score = float(expit((error - threshold) * 5 / max(threshold, 1e-8)))
                    pred = int(error >= threshold)
                    extra = {"reconstruction_error": error, "reconstruction_threshold": threshold}
                    score_type = "normalized reconstruction anomaly score; not probability"
                else:
                    score = float(torch.sigmoid(model(tensor)).item())
                    pred = int(score >= .5)
                    score_type = "uncalibrated neural sigmoid score"
                dl[name] = {"probability": score, "prediction": pred, "threshold": .5,
                            "latency_ms": (time.perf_counter() - start) * 1000,
                            "score_type": score_type, **extra}
        for result in [*ml.values(), *dl.values()]:
            if not np.isfinite(result["probability"]) or not 0 <= result["probability"] <= 1:
                raise ValueError("Non-finite or out-of-range model output")
        return ml, dl

    def evaluate(self, intake: dict[str, Any]) -> dict[str, Any]:
        start = time.perf_counter()
        ml, dl = self.predict_models(intake)
        xai = explain_single_claim(
            claim_vector=transform_single_claim(intake, self.preprocessor)[0],
            feature_names=self.feature_names, baseline_vector=self.baseline,
            model=self.ml["XGBoost"],
        )
        importance_sum = sum(r["normalized_importance"] for r in xai["all_attributions"])
        assert np.isclose(importance_sum, 1, atol=1e-5) or importance_sum == 0
        assert abs(xai["score"] - ml["XGBoost"]["probability"]) < 1e-5
        stage = time.perf_counter()
        dl_suite = {"models": dl, "mean_dl_risk_pct":
                    float(np.mean([r["probability"] for n, r in dl.items() if n != "Autoencoder"])) * 100}
        intake_suite = evaluate_intake_suite(intake)
        agentic = run_agentic_investigation(intake, ml, dl_suite, intake_suite, xai)
        agentic_ms = (time.perf_counter() - stage) * 1000
        stage = time.perf_counter()
        decision = self.decision.evaluate_claim(intake, ml, xai_explanation=xai, force_heuristic=True)
        decision_ms = (time.perf_counter() - stage) * 1000
        score = float(agentic["agentic_risk_pct"]) / 100
        return {"ml": ml, "dl": dl, "agentic": agentic, "decision": decision, "xai": xai,
                "agentic_result": {"probability": score, "prediction": int(score >= .5),
                                   "latency_ms": agentic_ms},
                "decision_result": {
                    # Positive means REFER for human review, NOT a fraud diagnosis.
                    "prediction": int(decision["verdict"] != "APPROVED"),
                    "latency_ms": decision_ms,
                    "verdict": decision["verdict"], "engine": decision["engine"]},
                "end_to_end_ms": (time.perf_counter() - start) * 1000}


def metrics_for(records: list[dict], name: str) -> dict:
    y = np.array([row["ground_truth"] for row in records])
    outputs = [row["outputs"][name] for row in records]
    pred = np.array([r["prediction"] for r in outputs])
    latency = np.array([r["latency_ms"] for r in outputs])
    # Paired nonparametric bootstrap describes uncertainty for this fixed cohort.
    # It does not account for dataset selection bias or geographic/domain shift.
    draws = np.random.default_rng(42).integers(0, len(y), size=(1000, len(y)))
    sampled_y, sampled_pred = y[draws], pred[draws]
    tp = ((sampled_y == 1) & (sampled_pred == 1)).sum(axis=1)
    denominator = sampled_y.sum(axis=1) + sampled_pred.sum(axis=1)
    bootstrap_f1 = np.divide(2 * tp, denominator, out=np.zeros(1000), where=denominator > 0)
    result = {"model": name, "n": len(y), "accuracy": float(accuracy_score(y, pred)),
              "precision": float(precision_score(y, pred, zero_division=0)),
              "recall": float(recall_score(y, pred, zero_division=0)),
              "f1": float(f1_score(y, pred, zero_division=0)),
              "f1_bootstrap_95ci": np.percentile(bootstrap_f1, [2.5, 97.5]).tolist(),
              "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist(),
              "latency_mean_ms": float(latency.mean()),
              "latency_p50_ms": float(np.percentile(latency, 50)),
              "latency_p95_ms": float(np.percentile(latency, 95)),
              "failures": 0}
    if name != "DecisionRules":
        scores = np.array([r["probability"] for r in outputs])
        result.update(roc_auc=float(roc_auc_score(y, scores)),
                      pr_auc=float(average_precision_score(y, scores)), threshold=.5,
                      score_is_calibrated=False)
    else:
        result.update(roc_auc=None, pr_auc=None,
                      metric_task="Policy referral sensitivity against fraud label; not LLM classification accuracy",
                      verdict_counts=dict(Counter(r["verdict"] for r in outputs)),
                      engine_counts=dict(Counter(r["engine"] for r in outputs)))
    return result


def validate_schema() -> dict:
    base = {"ClaimAmount": 1000, "ClaimDate": "2024-06-15", "PatientAge": 45,
            "PatientGender": "F", "ProviderSpecialty": "Cardiology", "PatientIncome": 60000,
            "PatientMaritalStatus": "Married", "PatientEmploymentStatus": "Employed",
            "ClaimType": "Routine", "ClaimSubmissionMethod": "Online", "Cluster": 0}
    tests = {"negative_amount": {"ClaimAmount": -1}, "negative_income": {"PatientIncome": -1},
             "age_over_120": {"PatientAge": 121}, "invalid_date": {"ClaimDate": "2024-02-30"},
             "unknown_specialty": {"ProviderSpecialty": "Unknown"},
             "unknown_method": {"ClaimSubmissionMethod": "Fax"},
             "target_in_payload": {"ClaimLegitimacy": "Fraud"},
             "nan_amount": {"ClaimAmount": float("nan")},
             "infinite_amount": {"ClaimAmount": float("inf")},
             "invalid_cluster": {"Cluster": 4}}
    rejected = []
    for name, changes in tests.items():
        try:
            ClaimInput(**{**base, **changes})
        except ValidationError:
            rejected.append(name)
    if len(rejected) != len(tests):
        raise AssertionError(f"Schema accepted invalid inputs: {set(tests) - set(rejected)}")
    return {"passed": len(rejected), "total": len(tests), "cases": rejected}


def validate_boundary_claims(runtime: MeasuredRuntime, base: dict) -> dict:
    """Valid extreme inputs must return finite outputs; no invented truth labels."""
    scenarios = {
        "zero_bill": {"ClaimAmount": 0}, "zero_income": {"PatientIncome": 0},
        "newborn": {"PatientAge": 0, "ProviderSpecialty": "Pediatrics"},
        "maximum_age": {"PatientAge": 120},
        "extreme_bill": {"ClaimAmount": 1_000_000_000},
        "high_income": {"PatientIncome": 1_000_000_000},
        "future_date": {"ClaimDate": "2035-12-31"},
        "paper_emergency": {"ClaimType": "Emergency", "ClaimSubmissionMethod": "Paper", "ClaimAmount": 1},
        "unemployed_single": {"PatientEmploymentStatus": "Unemployed", "PatientMaritalStatus": "Single"},
    }
    results = []
    for name, changes in scenarios.items():
        intake = ClaimInput(**{**base, **changes}).model_dump(mode="json", include=set(RAW_FIELDS))
        result = runtime.evaluate(intake)
        assert len(result["ml"]) == 6 and len(result["dl"]) == 5
        # Seven core tools always run; Agent K may add a counterfactual deep-dive.
        assert len(result["agentic"]["agent_tools"]) >= 7
        results.append({"case": name, "status": "passed", "ml_scores": {n: r["probability"] for n, r in result["ml"].items()},
                        "dl_scores": {n: r["probability"] for n, r in result["dl"].items()},
                        "decision": result["decision"]["verdict"], "agentic_verdict": result["agentic"]["agentic_verdict"],
                        "meaning": "Computational robustness check only; no clinical fraud ground truth"})
    original_ml, original_dl = runtime.predict_models(base)
    reference = np.array([r["probability"] for r in [*original_ml.values(), *original_dl.values()]])
    reference_features = transform_single_claim(base, runtime.preprocessor)
    invariances = []
    for status in ("Approved", "Denied", "Pending"):
        for label in ("Fraud", "Legitimate"):
            altered = {**base, "ClaimStatus": status, "ClaimLegitimacy": label,
                       "ground_truth_label": int(label == "Fraud")}
            assert np.array_equal(reference_features, transform_single_claim(altered, runtime.preprocessor)), "Outcome metadata changed the feature vector"
            ml, dl = runtime.predict_models(altered)
            actual = np.array([r["probability"] for r in [*ml.values(), *dl.values()]])
            # Parallel forest tree reductions can differ by machine-precision
            # summation order. Test mathematical equivalence, not bitwise identity.
            np.testing.assert_allclose(reference, actual, rtol=1e-12, atol=1e-12)
            assert np.array_equal(reference >= .5, actual >= .5), "Outcome metadata changed class decisions"
            invariances.append({"ClaimStatus": status, "ClaimLegitimacy": label,
                                "features_identical": True, "decisions_identical": True,
                                "max_abs_score_difference": float(np.max(np.abs(reference - actual)))})
    return {"passed": len(results), "cases": results, "metadata_invariance_tests": invariances}


def verified_workbook_split(raw: pd.DataFrame, runtime: MeasuredRuntime):
    """Reconstruct the saved holdout and verify the retrieval corpus stays train-only."""
    indices = np.arange(len(raw))
    train_indices, temp = train_test_split(indices, test_size=.30, random_state=42,
                                           stratify=(raw.ClaimLegitimacy == "Fraud").astype(int))
    validation_indices, test_indices = train_test_split(temp, test_size=.50, random_state=42,
                                                        stratify=(raw.iloc[temp].ClaimLegitimacy == "Fraud").astype(int))
    saved = np.load(PROCESSED_DATA_DIR / "X_test.npy")
    reconstructed = np.vstack([transform_single_claim(intake_from_row(raw.iloc[i]), runtime.preprocessor)
                               for i in test_indices])
    if saved.shape != reconstructed.shape or not np.allclose(saved, reconstructed, atol=1e-5):
        raise AssertionError("Raw held-out indices do not match the frozen X_test artifact")
    saved_labels = np.load(PROCESSED_DATA_DIR / "y_test.npy").ravel()
    workbook_labels = (raw.iloc[test_indices].ClaimLegitimacy == "Fraud").to_numpy(dtype=int)
    if not np.array_equal(saved_labels, workbook_labels):
        raise AssertionError("Raw held-out labels do not match the frozen y_test artifact")
    history = get_historical_knn_index()
    historical_rows = {r["dataset_row"] - 1 for r in history["records"]}
    assert historical_rows == set(train_indices), "Agentic retrieval corpus must contain training rows only"
    return train_indices, validation_indices, test_indices


def replay_workbook(report_path: Path) -> dict:
    """Run actual checkpoints on every holdout row and publish aggregate evidence."""
    raw = pd.read_excel(RAW_DATA_PATH)
    runtime = MeasuredRuntime()
    train, validation, heldout = verified_workbook_split(raw, runtime)
    records = []
    agent_routes = Counter()
    handoff_routes = Counter()
    handoff_routes_fraud = Counter()
    referral_overlap = Counter()
    tools_run = Counter()
    degraded = 0
    for row in raw.iloc[heldout].itertuples(index=False):
        fields = {key: getattr(row, key) for key in RAW_FIELDS}
        result = runtime.evaluate(intake_from_row(fields))
        investigation = result["agentic"]
        route = investigation["review_route"]
        agent_routes[route] += 1
        tools_run[len(investigation["agent_tools"])] += 1
        degraded += any(tool["status"] != "SUCCESS" for tool in investigation["agent_tools"])
        actual = int(row.ClaimLegitimacy == "Fraud")
        decision = result["decision"]
        handoff = build_review_handoff(decision, investigation)
        combined = handoff["route"]
        handoff_routes[combined] += 1
        if actual:
            handoff_routes_fraud[combined] += 1
        agent_refers = route != "ROUTINE_REVIEW"
        decision_refers = handoff["decision_route"] != "ROUTINE_REVIEW"
        referral_overlap[(agent_refers, decision_refers)] += 1
        records.append({
            "ground_truth": actual,
            "outputs": {**result["ml"], **result["dl"], "AgentK": result["agentic_result"],
                        "DecisionRules": result["decision_result"]},
            "agent_referred": int(agent_refers),
            "handoff_referred": int(combined != "ROUTINE_REVIEW"),
            "end_to_end_ms": result["end_to_end_ms"],
        })
        if len(records) % 100 == 0:
            print(f"Replayed {len(records)}/{len(heldout)} workbook rows", flush=True)

    labels = [row["ground_truth"] for row in records]
    referrals = [row["agent_referred"] for row in records]
    latencies = [row["end_to_end_ms"] for row in records]
    model_files = {**{name: MODELS_DIR / f"{name}.joblib" for name in ML_NAMES}, **CHECKPOINT_MAP}
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workbook": {"name": RAW_DATA_PATH.name, "rows": len(raw), "columns": len(raw.columns),
                     "sha256": hashlib.sha256(RAW_DATA_PATH.read_bytes()).hexdigest(),
                     "fraud_labels": int((raw.ClaimLegitimacy == "Fraud").sum()),
                     "missing_cells": int(raw.isna().sum().sum())},
        "split": {"train": len(train), "validation": len(validation), "holdout": len(heldout),
                  "holdout_fraud_labels": sum(labels), "feature_count": 29, "matches_saved_test": True},
        "checkpoints": {name: {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                        for name, path in model_files.items()},
        "metrics": [metrics_for(records, name) for name in (*ML_NAMES, *DL_NAMES, "AgentK", "DecisionRules")],
        "agent_routing": {"routes": dict(agent_routes), "tool_counts": dict(tools_run),
                          "rows_with_degraded_tools": degraded,
                          "referral_matrix": confusion_matrix(labels, referrals, labels=[0, 1]).tolist()},
        "review_handoff": {
            "routes": dict(handoff_routes), "fraud_labels_by_route": dict(handoff_routes_fraud),
            "referral_matrix": confusion_matrix(labels, [row["handoff_referred"] for row in records], labels=[0, 1]).tolist(),
            "referral_overlap": {"both": referral_overlap[(True, True)],
                                 "agent_only": referral_overlap[(True, False)],
                                 "decision_only": referral_overlap[(False, True)],
                                 "neither": referral_overlap[(False, False)]},
        },
        "runtime_ms": {"p50": float(np.median(latencies)), "p95": float(np.percentile(latencies, 95))},
        "scope": "Internal workbook holdout. Local Decision Rules and Agent K measured without cloud calls.",
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    pending = report_path.with_suffix(".tmp")
    pending.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    pending.replace(report_path)
    print(f"Verified {len(records)} holdout rows across 11 checkpoints, Agent K and local review rules", flush=True)
    return report


def run_validation(make_figures: bool = False) -> dict:
    start = time.perf_counter()
    raw = pd.read_excel(RAW_DATA_PATH)
    runtime = MeasuredRuntime()
    train_indices, validation_indices, test_indices = verified_workbook_split(raw, runtime)
    names = [*ML_NAMES, *DL_NAMES, "AgentK", "DecisionRules"]
    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runtime": {"python": platform.python_version(), "torch": torch.__version__, "device": "cpu", "torch_threads": 2, "random_forest_workers": 1},
        "dataset": {"path": str(RAW_DATA_PATH.relative_to(PROJECT_ROOT)),
                    "sha256": hashlib.sha256(RAW_DATA_PATH.read_bytes()).hexdigest(),
                    "rows": len(raw), "columns": len(raw.columns),
                    "class_counts": {str(k): int(v) for k, v in raw.ClaimLegitimacy.value_counts().items()},
                    "missing_cells": int(raw.isna().sum().sum())},
        "provenance": {"learned_models": 11, "feature_count": 29,
                       "excluded_predictors": ["ClaimStatus", "ClaimLegitimacy", "ground_truth_label", "identifiers"],
                       "agentic": "Deterministic seven-tool weighted evidence orchestration; not an independently trained LLM",
                       "decision": "Local policy rules forced for reproducible batch; no live cloud calls",
                       "retrieval_corpus": "3150 training rows only; no held-out or validation labels indexed",
                       "limitations": ["Single repository workbook, external origin/clinical authenticity unverified",
                                       "Core 100 intentionally balanced and may overlap training; demonstration stress cohort only",
                                       "675 test cases share data source and include synthetic Cluster artifact",
                                       "Decision referral is not an automated medical/payment decision",
                                       "Latency measured on this CPU, model-only excludes preprocessing; Agent K includes intake models",
                                       "XAI grouped training-mean replacement is measured, non-additive and non-causal; optional SHAP availability is separate",
                                       "UI and API integration tested separately"]},
        "invalid_input_tests": validate_schema(),
        "valid_boundary_tests": validate_boundary_claims(runtime, intake_from_row(raw.iloc[test_indices[0]])),
        "cohorts": {}, "artifacts": {}}
    for name in ML_NAMES:
        path = MODELS_DIR / f"{name}.joblib"
        report["artifacts"][name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    for name, path in CHECKPOINT_MAP.items():
        report["artifacts"][name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    for cohort_name, frame in (("balanced_100", core_benchmark_rows(raw)), ("heldout_675", raw.iloc[test_indices])):
        records = []
        for sequence, (index, row) in enumerate(frame.iterrows(), 1):
            intake = intake_from_row(row)
            evaluation = runtime.evaluate(intake)
            outputs = {**evaluation["ml"], **evaluation["dl"], "AgentK": evaluation["agentic_result"],
                       "DecisionRules": evaluation["decision_result"]}
            records.append({"source_row": int(index) + 1, "source_claim_id": str(row.ClaimID),
                            "ground_truth": int(row.ClaimLegitimacy == "Fraud"),
                            "outputs": outputs, "end_to_end_ms": evaluation["end_to_end_ms"],
                            "agentic_tool_count": len(evaluation["agentic"]["agent_tools"]),
                            "xai": {"method": evaluation["xai"]["method"],
                                    "attributions": evaluation["xai"]["all_attributions"],
                                    "is_additive": evaluation["xai"]["is_additive"],
                                    "is_causal": evaluation["xai"]["is_causal"]},
                            "decision_engine": evaluation["decision"]["engine"]})
            if sequence % 50 == 0 or sequence == len(frame):
                print(f"[{cohort_name}] {sequence}/{len(frame)} cases; all 13 outputs measured", flush=True)
        report["cohorts"][cohort_name] = {
            "cases": len(records), "fraud_cases": sum(r["ground_truth"] for r in records),
            "training_overlap": len(set(frame.index) & set(train_indices)),
            "validation_overlap": len(set(frame.index) & set(validation_indices)),
            "metrics": [metrics_for(records, name) for name in names], "records": records,
            "end_to_end_p50_ms": float(np.median([r["end_to_end_ms"] for r in records])),
            "end_to_end_p95_ms": float(np.percentile([r["end_to_end_ms"] for r in records], 95))}
        report["execution_status"] = "running; completed model cohorts checkpointed"
        checkpoint = EVALUATION_DIR / "cross_paradigm_validation.tmp"
        checkpoint.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
        checkpoint.replace(EVALUATION_DIR / "cross_paradigm_validation.json")
    report["duration_seconds"] = time.perf_counter() - start
    report["execution_status"] = "passed"
    EVALUATION_DIR.mkdir(exist_ok=True)
    target = EVALUATION_DIR / "cross_paradigm_validation.json"
    target.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    rows = []
    for cohort, info in report["cohorts"].items():
        rows.extend({"cohort": cohort, **r} for r in info["metrics"])
    pd.DataFrame(rows).to_csv(EVALUATION_DIR / "cross_paradigm_metrics.csv", index=False)
    if make_figures:
        render_validation_figures(report, raw)
    print(f"PASS: {775 * 13} measured outputs; schema {report['invalid_input_tests']['passed']}/10; {target}")
    print(pd.DataFrame(report["cohorts"]["heldout_675"]["metrics"])[["model", "f1", "pr_auc", "latency_p95_ms"]].to_string(index=False))
    return report


def render_validation_figures(report: dict, raw: pd.DataFrame) -> None:
    """Publication figures directly from measured held-out evidence, not constants."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": "white"})
    metrics = report["cohorts"]["heldout_675"]["metrics"]
    classifiers = [r for r in metrics if r["model"] != "DecisionRules"]
    names = [r["model"] for r in classifiers]
    colors = ["#37648a"] * 6 + ["#5b8072"] * 5 + ["#a77834"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, key, label in zip(axes, ["f1", "pr_auc"], ["F1 at fixed 0.50 score threshold", "Average precision (PR-AUC)"]):
        ax.barh(names[::-1], [r[key] for r in classifiers][::-1], color=colors[::-1])
        ax.set_xlim(0, 1.08)
        ax.set_xlabel(label)
        ax.grid(axis="x", alpha=.15)
    fig.suptitle("Measured held-out comparison · 675 claims / 40 fraud\n11 learned models + deterministic Agent K; no cloud LLM accuracy claim", fontsize=13)
    fig.tight_layout()
    fig.savefig(EVALUATION_DIR / "verified_cross_paradigm.png", dpi=220)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.barh([r["model"] for r in metrics][::-1], [r["latency_p95_ms"] for r in metrics][::-1], color=(colors + ["#9c6377"])[::-1])
    ax.set_xscale("log")
    ax.set_xlabel("p95 execution time per claim (ms, logarithmic scale)")
    ax.set_title("Local CPU timing · warmed artifacts · model forward excludes preprocessing\nAgent K includes intake model calls; decision rules are policy triage")
    ax.grid(axis="x", alpha=.15)
    fig.tight_layout()
    fig.savefig(EVALUATION_DIR / "verified_latency.png", dpi=220)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    raw.ClaimLegitimacy.value_counts().plot.bar(ax=axes[0], color=["#5b8072", "#b56858"], rot=0)
    axes[0].set_title("Workbook class distribution")
    axes[0].set_ylabel("Claims (N=4,500)")
    for label, color in [("Legitimate", "#5b8072"), ("Fraud", "#b56858")]:
        subset = raw[raw.ClaimLegitimacy == label]
        axes[1].hist(subset.ClaimAmount, bins=35, alpha=.55, label=label, color=color)
        axes[2].scatter(subset.PatientIncome, subset.ClaimAmount, s=6, alpha=.3, color=color, label=label)
    axes[1].set_title("Billing amount distribution")
    axes[1].set_xlabel("Claim amount (dataset units)")
    axes[1].legend()
    axes[2].set_title("Income vs claim amount")
    axes[2].set_xlabel("Patient income (dataset units)")
    axes[2].set_ylabel("Claim amount (dataset units)")
    fig.suptitle("Repository dataset audit · external clinical provenance unverified")
    fig.tight_layout()
    fig.savefig(EVALUATION_DIR / "verified_dataset.png", dpi=220)
    plt.close(fig)
    for name in ("verified_cross_paradigm.png", "verified_latency.png", "verified_dataset.png"):
        for directory in (APPROACH_ROOT / "paper" / "figures", PROJECT_ROOT / "submission" / "figures"):
            directory.mkdir(parents=True, exist_ok=True)
            shutil.copy2(EVALUATION_DIR / name, directory / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figures", action="store_true", help="Also render optional research figures")
    parser.add_argument("--heldout-report", type=Path, help="Replay only the verified holdout and write aggregate evidence")
    args = parser.parse_args()
    if args.heldout_report:
        replay_workbook(args.heldout_report)
    else:
        run_validation(make_figures=args.figures)
