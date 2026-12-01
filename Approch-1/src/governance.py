"""Model governance: inventory with checksums, and input/score drift monitoring.

Implements MRM-1.1 (inventory) and MRM-2.1 (monitoring) from
``knowledge/policy/model_risk_policy.md``. Drift uses the population stability
index (PSI) between the training split of the workbook and the claims that
reviewers have submitted through the portal.
"""
from __future__ import annotations

import hashlib
import json
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from .config import RAW_DATA_PATH
from .database import get_connection

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MIN_DRIFT_CLAIMS = 30
NUMERIC = ("ClaimAmount", "PatientIncome", "PatientAge")
CATEGORICAL = ("ClaimType", "ProviderSpecialty", "ClaimSubmissionMethod", "PatientGender")
COLUMNS = {"ClaimAmount": "claim_amount", "PatientIncome": "patient_income", "PatientAge": "patient_age",
           "ClaimType": "claim_type", "ProviderSpecialty": "provider_specialty",
           "ClaimSubmissionMethod": "claim_submission_method", "PatientGender": "patient_gender"}
INVENTORY = [
    ("Approach 1 · baseline-29", "Approch-1/models", ["LogisticRegression", "RandomForest", "XGBoost", "SVM",
                                                       "GradientBoosting", "DenseMLP"], ".joblib", 29),
    ("Intake-28 (no Cluster) · served by Claim Intelligence", "submission/models/intake",
     ["XGBoost", "RandomForest", "GradientBoosting", "SVM", "LogisticRegression"], ".joblib", 28),
    ("Intake-28 neural", "submission/models/intake", ["MLP", "ResidualMLP", "CNN1D"], ".pt", 28),
    ("Approach 2 · PyTorch-29", "Approch-2-DL/models", ["mlp/mlp_best", "residualmlp/residualmlp_best",
                                                         "cnn1d/cnn1d_best", "tabtransformer/tabtransformer_best",
                                                         "autoencoder/autoencoder_best"], ".pt", 29),
]


@lru_cache(maxsize=64)
def _sha256(path: str, mtime_ns: int, size: int) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _metrics_index() -> Dict[tuple, Dict[str, float]]:
    path = PROJECT_ROOT / "submission" / "results" / "metrics.csv"
    try:
        frame = pd.read_csv(path)
    except OSError:
        return {}
    frame = frame[(frame.split == "test") & (frame.policy == "validation_f1")]
    return {(row.scenario, row.model): {"test_f1": float(row.f1), "test_ap": float(row.ap), "threshold": float(row.threshold)}
            for row in frame.itertuples()}


def model_inventory() -> Dict[str, Any]:
    metrics = _metrics_index()
    models: List[Dict[str, Any]] = []
    for family, folder, names, suffix, features in INVENTORY:
        for name in names:
            path = PROJECT_ROOT / folder / f"{name}{suffix}"
            entry = {"family": family, "model": name.split("/")[-1].replace("_best", ""),
                     "path": f"{folder}/{name}{suffix}", "feature_count": features, "present": path.is_file()}
            if path.is_file():
                stat = path.stat()
                entry.update(bytes=stat.st_size, sha256=_sha256(str(path), stat.st_mtime_ns, stat.st_size),
                             modified=pd.Timestamp(stat.st_mtime, unit="s", tz="UTC").isoformat(timespec="seconds"))
            if folder == "submission/models/intake":
                entry["evaluation"] = metrics.get(("intake", entry["model"]))
            models.append(entry)
    audit = PROJECT_ROOT / "submission" / "results" / "research_audit.json"
    validation = None
    if audit.is_file():
        data = json.loads(audit.read_text(encoding="utf-8"))
        validation = {"generated_utc": data["generated_utc"], "shortcut_finding": data["shortcut_audit"]["finding"],
                      "serving_calibration": data["serving"].get("calibration_served"),
                      "conformal_alpha": data["serving"]["conformal"]["alpha"]}
    return {"models": models, "present": sum(m["present"] for m in models), "total": len(models),
            "validation": validation, "policy": "MRM-1.1 inventory; MRM-1.2 validation before use"}


def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3 or len(current) == 0:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    ref = np.clip(np.histogram(reference, edges)[0] / len(reference), 1e-4, None)
    cur = np.clip(np.histogram(current, edges)[0] / len(current), 1e-4, None)
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def categorical_psi(reference: pd.Series, current: pd.Series) -> float:
    levels = sorted(set(reference) | set(current))
    ref = reference.value_counts(normalize=True).reindex(levels, fill_value=0).clip(lower=1e-4).to_numpy()
    cur = current.value_counts(normalize=True).reindex(levels, fill_value=0).clip(lower=1e-4).to_numpy()
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def _band(value: float) -> str:
    return "stable" if value < 0.10 else "moderate shift" if value < 0.25 else "major shift"


@lru_cache(maxsize=1)
def _reference() -> pd.DataFrame:
    from sklearn.model_selection import train_test_split
    frame = pd.read_excel(RAW_DATA_PATH)
    y = (frame["ClaimLegitimacy"] == "Fraud").astype(int)
    train, _ = train_test_split(np.arange(len(frame)), test_size=0.30, random_state=42, stratify=y)
    return frame.iloc[train][list(COLUMNS)].reset_index(drop=True)


def drift_report(cohort: str = "submitted") -> Dict[str, Any]:
    """PSI per feature: training split versus portal claims (``submitted``) or the benchmark cohort."""
    flag = {"submitted": 0, "benchmark": 1}[cohort]
    with closing(get_connection()) as conn:
        rows = [dict(r) for r in conn.execute(
            f"SELECT {', '.join(COLUMNS.values())} FROM claims WHERE is_mock_sample = ?", (flag,))]
    current = pd.DataFrame(rows).rename(columns={v: k for k, v in COLUMNS.items()})
    reference = _reference()
    report = {"cohort": cohort, "reference": "workbook training split (stratified 70 %, seed 42)",
              "reference_claims": int(len(reference)), "current_claims": int(len(current)),
              "minimum_claims": MIN_DRIFT_CLAIMS, "policy": "MRM-2.1: PSI < 0.10 stable; 0.10-0.25 investigate; > 0.25 revalidate",
              "features": []}
    if len(current) < MIN_DRIFT_CLAIMS:
        report["status"] = "insufficient_data"
        report["message"] = f"{len(current)} claims available; at least {MIN_DRIFT_CLAIMS} are needed for a stable PSI."
        return report
    for column in NUMERIC:
        value = psi(reference[column].to_numpy(float), pd.to_numeric(current[column], errors="coerce").dropna().to_numpy(float))
        report["features"].append({"feature": column, "kind": "numeric", "psi": round(value, 4), "band": _band(value),
                                   "reference_median": float(reference[column].median()),
                                   "current_median": float(pd.to_numeric(current[column], errors="coerce").median())})
    for column in CATEGORICAL:
        value = categorical_psi(reference[column].astype(str), current[column].astype(str))
        report["features"].append({"feature": column, "kind": "categorical", "psi": round(value, 4), "band": _band(value)})
    worst = max(report["features"], key=lambda f: f["psi"])
    report["status"] = worst["band"]
    report["worst_feature"] = worst["feature"]
    return report
