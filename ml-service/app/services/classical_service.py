"""Classical ML inference service using Ganesh's fitted preprocessor and joblib models.

All six model artifacts (including the DenseMLP comparator) are loaded lazily and
cached from Approch-1/models/.
The preprocessor is from Approch-1/data/processed/preprocessor.joblib.
This module DOES NOT retrain or modify Ganesh's model files.
"""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy.special import expit

from app.schemas.claims import ClaimInput, PredictionResponse
from app.services.inference_integrity import InferenceIntegrityError, finite_scalar

PROJECT_ROOT = Path(__file__).resolve().parents[3]
APPROCH_1_ROOT = PROJECT_ROOT / "Approch-1"
PREPROCESSOR_PATH = APPROCH_1_ROOT / "data" / "processed" / "preprocessor.joblib"
MODELS_DIR = APPROCH_1_ROOT / "models"

SUPPORTED_MODELS = {
    "LogisticRegression",
    "RandomForest",
    "XGBoost",
    "SVM",
    "GradientBoosting",
    "DenseMLP",
}


@lru_cache(maxsize=1)
def _load_preprocessor() -> Any:
    if not PREPROCESSOR_PATH.is_file():
        raise FileNotFoundError(f"Preprocessor not found: {PREPROCESSOR_PATH}")
    preprocessor = joblib.load(PREPROCESSOR_PATH)
    if not hasattr(preprocessor, "transform"):
        raise TypeError("Loaded artifact is not a scikit-learn transformer")
    return preprocessor


@lru_cache(maxsize=6)
def _load_model(model_name: str) -> Any:
    if model_name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model: {model_name!r}. Choose from {sorted(SUPPORTED_MODELS)}")
    path = MODELS_DIR / f"{model_name}.joblib"
    if not path.is_file():
        raise FileNotFoundError(f"Model file not found: {path}")
    try:
        model = joblib.load(path)
        # Limit inference parallelism in memory; never rewrite the checkpoint.
        if hasattr(model, 'n_jobs'):
            model.set_params(n_jobs=1)
        return model
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            f"Model {model_name} requires package {exc.name!r} which is not installed in the ML service environment."
        ) from exc


def _frame_from_claim(claim: ClaimInput) -> pd.DataFrame:
    """Convert ClaimInput to the feature DataFrame expected by the preprocessor."""
    claim_data = claim.model_dump()
    claim_date: date = claim_data["ClaimDate"]
    row = {
        "ClaimAmount": claim_data["ClaimAmount"],
        "PatientAge": claim_data["PatientAge"],
        "PatientGender": claim_data["PatientGender"],
        "ProviderSpecialty": claim_data["ProviderSpecialty"],
        "PatientIncome": claim_data["PatientIncome"],
        "PatientMaritalStatus": claim_data["PatientMaritalStatus"],
        "PatientEmploymentStatus": claim_data["PatientEmploymentStatus"],
        "ClaimType": claim_data["ClaimType"],
        "ClaimSubmissionMethod": claim_data["ClaimSubmissionMethod"],
        "Cluster": claim_data["Cluster"],
        "ClaimYear": claim_date.year,
        "ClaimMonth": claim_date.month,
        "ClaimDayOfWeek": claim_date.weekday(),
    }
    return pd.DataFrame([row], columns=list(row.keys()))


def transform_claim(claim: ClaimInput) -> np.ndarray:
    """Prepare exactly one frozen feature vector, excluding descriptive metadata."""
    preprocessor = _load_preprocessor()
    raw_frame = _frame_from_claim(claim)
    features = np.asarray(preprocessor.transform(raw_frame), dtype=np.float32)
    if features.shape != (1, 29):
        raise ValueError(f"Preprocessor produced unexpected shape: {features.shape}")
    if not np.isfinite(features).all():
        raise ValueError("Preprocessor produced non-finite features")
    return features


def predict_classical(claim: ClaimInput, model_name: str) -> PredictionResponse:
    return predict_classical_features(transform_claim(claim), model_name)


def predict_classical_features(features: np.ndarray, model_name: str) -> PredictionResponse:
    """Score an already validated frozen vector; used by the compare endpoint."""
    if features.shape != (1, 29) or not np.isfinite(features).all():
        raise InferenceIntegrityError("Invalid frozen feature vector")
    model = _load_model(model_name)

    # Get fraud probability
    if not np.array_equal(getattr(model, "classes_", None), [0, 1]):
        raise InferenceIntegrityError("Unexpected classifier class contract")
    if hasattr(model, "predict_proba"):
        try:
            probabilities = np.asarray(model.predict_proba(features), dtype=np.float64)
        except (ValueError, TypeError, OverflowError) as exc:
            raise InferenceIntegrityError("Invalid classifier probabilities") from exc
        if (probabilities.shape != (1, 2) or not np.isfinite(probabilities).all()
                or np.any(probabilities < 0) or np.any(probabilities > 1)
                or not np.isclose(probabilities.sum(), 1.0, rtol=0, atol=1e-5)):
            raise InferenceIntegrityError("Invalid classifier probabilities")
        score = float(probabilities[0, 1])
    else:
        # SVM with decision_function — convert via sigmoid
        margin = finite_scalar(model.decision_function(features))
        score = float(expit(margin))

    return PredictionResponse(
        model_name=model_name,
        model_version=f"{model_name}.joblib",
        prediction="Fraud" if score >= 0.5 else "Legitimate",
        fraud_score=score,
        score_is_calibrated=False,
        feature_count=features.shape[1],
        feature_contract="Approch-1 frozen 29-feature leakage-excluded baseline",
        consumed_input_fields=[
            "ClaimAmount", "ClaimDate", "PatientAge", "PatientGender",
            "ProviderSpecialty", "PatientIncome", "PatientMaritalStatus",
            "PatientEmploymentStatus", "ClaimType", "ClaimSubmissionMethod", "Cluster",
        ],
        excluded_input_fields=[
            "ClaimID", "PatientID", "ProviderID", "DiagnosisCode",
            "ProcedureCode", "ClaimStatus", "ProviderLocation", "ClaimLegitimacy",
        ],
    )
