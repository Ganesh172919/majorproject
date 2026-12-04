"""Prediction API endpoints for both Deep Learning and Classical ML approaches."""
import logging
import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.schemas.claims import ClaimInput, PredictionResponse
from app.services.classical_service import predict_classical, predict_classical_features, transform_claim, SUPPORTED_MODELS
from app.services.dl_service import predict_dl, predict_dl_features, DLModelName, CHECKPOINT_MAP
from app.services.inference_integrity import InferenceIntegrityError

router = APIRouter()
logger = logging.getLogger("ml-service.predictions")

ClassicalModelName = Literal[
    "LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"
]


def compare(claim, models, predictor):
    started = time.perf_counter()
    try:
        features = transform_claim(claim)
        results = []
        for name in models:
            model_started = time.perf_counter()
            result = predictor(features, name).model_dump()
            result['latency_ms'] = round((time.perf_counter() - model_started) * 1000, 3)
            results.append(result)
        return {'results': results, 'total_latency_ms': round((time.perf_counter() - started) * 1000, 3)}
    except (FileNotFoundError, ModuleNotFoundError, InferenceIntegrityError) as exc:
        raise HTTPException(503, 'A required model artifact or runtime is unavailable') from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post('/predict/ml/compare', tags=['classical-ml'])
def compare_ml(claim: ClaimInput):
    return compare(claim, list(ClassicalModelName.__args__), predict_classical_features)


@router.post('/predict/dl/compare', tags=['deep-learning'])
def compare_dl(claim: ClaimInput):
    return compare(claim, list(CHECKPOINT_MAP), predict_dl_features)


# ─── Classical ML endpoint ───────────────────────────────────────────────────

@router.post("/predict/ml", response_model=PredictionResponse, tags=["classical-ml"])
def predict_ml_endpoint(
    claim: ClaimInput,
    model: ClassicalModelName = Query(default="RandomForest", description="Classical ML model to use"),
) -> PredictionResponse:
    """Run classical ML inference using Ganesh's trained scikit-learn models."""
    started_at = time.perf_counter()
    logger.info("prediction.started paradigm=classical model=%s", model)
    try:
        result = predict_classical(claim, model)
        logger.info(
            "prediction.completed paradigm=classical model=%s prediction=%s score=%.4f duration_ms=%d",
            model, result.prediction, result.fraud_score, round((time.perf_counter() - started_at) * 1000),
        )
        return result
    except (FileNotFoundError, ModuleNotFoundError, InferenceIntegrityError) as exc:
        raise HTTPException(status_code=503, detail="A required model artifact, runtime or valid output is unavailable") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# ─── Deep Learning endpoints ────────────────────────────────────────────────

@router.post("/predict/dl", response_model=PredictionResponse, tags=["deep-learning"])
def predict_dl_endpoint(
    claim: ClaimInput,
    model: DLModelName = Query(default="MLP", description="Approach 2 DL architecture to use"),
) -> PredictionResponse:
    """Run Approach 2 Deep Learning inference (MLP, ResidualMLP, CNN1D, TabTransformer, Autoencoder)."""
    started_at = time.perf_counter()
    logger.info("prediction.started paradigm=deep-learning model=%s", model)
    try:
        result = predict_dl(claim, model)
        logger.info(
            "prediction.completed paradigm=deep-learning model=%s prediction=%s score=%.4f duration_ms=%d",
            model, result.prediction, result.fraud_score, round((time.perf_counter() - started_at) * 1000),
        )
        return result
    except (FileNotFoundError, ModuleNotFoundError, InferenceIntegrityError) as exc:
        raise HTTPException(status_code=503, detail="A required model artifact, runtime or valid output is unavailable") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/predict", response_model=PredictionResponse, tags=["deep-learning"])
def predict_default(
    claim: ClaimInput,
    model: DLModelName = Query(default="MLP", description="Approach 2 DL architecture to use"),
) -> PredictionResponse:
    """Default prediction endpoint (points to Deep Learning model, defaults to MLP)."""
    started_at = time.perf_counter()
    logger.info("prediction.started paradigm=deep-learning model=%s", model)
    try:
        result = predict_dl(claim, model)
        logger.info(
            "prediction.completed paradigm=deep-learning model=%s prediction=%s score=%.4f duration_ms=%d",
            model, result.prediction, result.fraud_score, round((time.perf_counter() - started_at) * 1000),
        )
        return result
    except (FileNotFoundError, ModuleNotFoundError, InferenceIntegrityError) as exc:
        raise HTTPException(status_code=503, detail="A required model artifact, runtime or valid output is unavailable") from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
