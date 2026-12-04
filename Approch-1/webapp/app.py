"""
FastAPI Interactive Claims Evaluation & Decision Model Web Service.
===================================================================
Hosts the dedicated web application (http://127.0.0.1:8001) for Approach 1:
  - Interactive Medical Insurance Claims Adjudication Portal
  - Real-time simultaneous inference across 6 ML/DL models:
    * Logistic Regression (L2 Balanced)
    * Random Forest (Breiman Bagging, 300 Trees)
    * XGBoost (Gradient Tree Boosting, scale_pos_weight=15.67)
    * Support Vector Machine (RBF Kernel, Platt Probability Calibration)
    * Histogram-Based Gradient Boosting (Discrete Integer Binning)
    * Tabular Deep Learning Multi-Layer Perceptron (DenseMLP 128-64-32 ReLU)
  - Local Explainable AI (XAI) Waterfall Feature Attribution
  - LLM Decision Model (OpenRouter Free Reasoning Models) with
    automatic fallback to deterministic Clinical Heuristic Decision Engine
  - Persistent SQLite Auditing (`database/claims_decision.db`)
  - 5-Tab IEEE Conference Benchmark Modal & Publication PDF Downloads

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, List, Optional, Literal
from datetime import date, datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, suppress
from contextvars import copy_context
import asyncio
from tempfile import TemporaryDirectory
from functools import lru_cache
from uuid import uuid4
from pathlib import Path
import os
import sys
import json
import time
import re
from starlette.concurrency import run_in_threadpool
import numpy as np
import pandas as pd
import joblib

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.exceptions import RequestValidationError
from starlette.background import BackgroundTask
from pydantic import BaseModel, Field, ConfigDict, field_validator, ValidationError
from src.decision_binding import decision_request_binding

# Ensure Approach 1 root and siblings are in sys.path
APPROACH_ROOT = Path(__file__).resolve().parents[1]
ROOT_PROJECT = APPROACH_ROOT.parent
ML_SERVICE_DIR = ROOT_PROJECT / "ml-service"
DL_SCRIPTS_DIR = ROOT_PROJECT / "Approch-2-DL" / "scripts"

if str(APPROACH_ROOT) not in sys.path:
    sys.path.insert(0, str(APPROACH_ROOT))
if str(ML_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(ML_SERVICE_DIR))
if str(DL_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(DL_SCRIPTS_DIR))

from src.config import (
    MODELS_DIR,
    PROCESSED_DATA_DIR,
    EVALUATION_DIR,
    WEBAPP_HOST,
    WEBAPP_PORT,
    OPENROUTER_KEY_POOL,
    GEMINI_MODEL,
)
from src.preprocessor import transform_single_claim, transform_batch_claims
from src.xai import explain_single_claim
from src.inference_integrity import InferenceIntegrityError, classifier_scores
from src.decision_model import ClaimDecisionModel, build_review_handoff, validate_model_override
from src.structured_decisions import DECISION_MODELS
from src.database import (
    init_db,
    seed_sample_users,
    save_claim,
    save_evaluation,
    save_adjudication_audit,
    get_recent_claims,
    get_claim_details,
    get_users
)
from src.runtime_state import record_telemetry, read_telemetry
from src.provider_runtime import LANGUAGE, REQUEST_USER_ID, language_from_header
from src.privacy import run_retention, PRIVACY_NOTICE_VERSION
from src.logger import get_webapp_logger
from src.auth_and_chat import demo_login_available, router as auth_and_chat_router, resolve_current_user, require_user
from webapp.library import PRESENTATION, pdf_metadata, pdf_page_response, router as library_router
from webapp.operations import router as operations_router
from webapp.prevention_routes import router as prevention_router
from webapp.document_review_routes import router as document_review_router
from webapp.privacy_routes import router as privacy_router
from src.agentic_engine import (
    get_intake_resources,
    evaluate_intake_suite,
    get_historical_knn_index,
    run_agentic_investigation,
    get_dl_laboratory_summary,
    get_four_regime_matrix,
    get_documentation_catalog,
    read_documentation_item,
)

# Module-level structured logger
logger = get_webapp_logger("approach1.webapp")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Preload checkpoints once at startup (replaces deprecated ``on_event``)."""
    logger.info("FastAPI server starting up; preloading models and resources...")
    get_loaded_resources()
    await run_in_threadpool(run_retention)
    for warmup in (get_intake_resources, get_historical_knn_index, get_dl_laboratory_summary, get_four_regime_matrix):
        try:
            warmup()
        except Exception as exc:  # optional evidence; core evaluation still works
            logger.warning(f"Optional unified pre-warm warning ({warmup.__name__}): {exc}")
    logger.info("FastAPI server initialization complete; ready to receive requests.")
    with ThreadPoolExecutor(max_workers=4, thread_name_prefix="agent-summary") as summaries:
        _app.state.agent_summaries = summaries
        async def daily_retention():
            while True:
                await asyncio.sleep(86400)
                try:
                    await run_in_threadpool(run_retention)
                except Exception as exc:
                    logger.warning('Retention task unavailable: %s', type(exc).__name__)
        retention_task = asyncio.create_task(daily_retention())
        try:
            yield
        finally:
            retention_task.cancel()
            with suppress(asyncio.CancelledError):
                await retention_task
            from src.pdf_runtime import shutdown
            shutdown()


# Initialize FastAPI App
app = FastAPI(
    title="Healthcare Fraud & Decision Intelligence Hub",
    description="Unified evaluation portal for classical ML, PyTorch, Agent K and OpenRouter Decisions.",
    version="3.1.0",
    lifespan=lifespan,
)
app.include_router(auth_and_chat_router)
app.include_router(library_router)
app.include_router(operations_router)
app.include_router(prevention_router)
app.include_router(document_review_router)
app.include_router(privacy_router)


@app.exception_handler(InferenceIntegrityError)
async def unavailable_model_evidence(request: Request, exc: InferenceIntegrityError):
    return JSONResponse(status_code=503, content={"detail": "Valid model evidence is unavailable; no score or verdict was generated"})


@app.exception_handler(RequestValidationError)
async def invalid_intake_response(request: Request, exc: RequestValidationError):
    # Default errors echo input values, including secrets/nonfinite floats.
    # Return only actionable field locations and validation messages.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": list(error["loc"]), "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]})

# Request logs contain timings and routes only: never patient data, credentials,
# cookies, request bodies or query strings. SQLite retains 200 rows per user.


@app.middleware("http")
async def record_request_telemetry(request: Request, call_next):
    incoming = request.headers.get('x-request-id', '')
    request_id = incoming if re.fullmatch(r'[A-Za-z0-9-]{1,64}', incoming) else uuid4().hex[:12]
    request.state.request_id = request_id
    language_token = LANGUAGE.set(language_from_header(request.headers.get('accept-language','')))
    principal_token = REQUEST_USER_ID.set(None)
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers['X-Worker-Pid'] = str(os.getpid())
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response
    finally:
        owner = getattr(request.state, "auth_user_id", None)
        if owner is not None:
            record = {
                "request_id": request_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "method": request.method, "path": getattr(request.scope.get("route"), "path", "[unmatched]"),
                "status": status,
                "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            }
            try:
                await run_in_threadpool(record_telemetry, owner, record)
            except Exception as exc:
                logger.warning('Request telemetry unavailable: %s', type(exc).__name__)
        LANGUAGE.reset(language_token)
        REQUEST_USER_ID.reset(principal_token)

# Setup directories and templates
WEBAPP_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = WEBAPP_DIR / "templates"
STATIC_DIR = WEBAPP_DIR / "static"
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Lazy cache for preloaded models and preprocessor
CACHE = {
    'preprocessor': None,
    'feature_names': None,
    'baseline_vector': None,
    'models': {},
    'decision_model': None
}


def get_loaded_resources():
    """Loads and caches models, preprocessor, and feature names into application memory."""
    if CACHE['preprocessor'] is None:
        logger.info("Initializing SQLite database and seeding default personas...")
        init_db()
        seed_sample_users()

        prep_path = PROCESSED_DATA_DIR / 'preprocessor.joblib'
        if prep_path.exists():
            CACHE['preprocessor'] = joblib.load(prep_path)
            logger.info(f"Loaded ColumnTransformer from {prep_path}")

        feat_path = PROCESSED_DATA_DIR / 'feature_names.txt'
        if feat_path.exists():
            with open(feat_path, 'r', encoding='utf-8') as f:
                CACHE['feature_names'] = [line.strip() for line in f if line.strip()]
            logger.info(f"Loaded {len(CACHE['feature_names'])} canonical feature names")

        # Baseline mean vector for XAI from training data
        train_path = PROCESSED_DATA_DIR / 'X_train.npy'
        if train_path.exists():
            X_tr = np.load(train_path)
            CACHE['baseline_vector'] = np.mean(X_tr, axis=0)
            logger.info(f"Computed XAI baseline vector (shape {CACHE['baseline_vector'].shape})")

        # Load all 5 Classical ML models + 1 Tabular Deep Learning MLP model
        model_names = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'DenseMLP']
        for name in model_names:
            m_path = MODELS_DIR / f"{name}.joblib"
            if m_path.exists():
                CACHE['models'][name] = joblib.load(m_path)
                if hasattr(CACHE['models'][name], 'get_params') and 'n_jobs' in CACHE['models'][name].get_params():
                    CACHE['models'][name].set_params(n_jobs=1)
                logger.info(f"Preloaded model '{name}' into memory cache")
            else:
                logger.warning(f"Model checkpoint not found: {m_path}")

        CACHE['decision_model'] = ClaimDecisionModel()
        logger.info("Instantiated ClaimDecisionModel agent")

    return CACHE


from src.india_metadata import IndiaMetadata


class ClaimInput(BaseModel):
    """Validate intake before inference; unknown categories must not become all-zero OHE."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    user_id: int = Field(default=1, ge=1, description="Demo adjudicator persona ID")
    PatientAge: int = Field(ge=0, le=120)
    PatientGender: Literal["F", "M"]
    PatientIncome: float = Field(ge=0, le=1e9)
    PatientMaritalStatus: Literal["Divorced", "Married", "Single", "Widowed"]
    PatientEmploymentStatus: Literal["Employed", "Retired", "Student", "Unemployed"]
    ProviderSpecialty: Literal["Cardiology", "General Practice", "Neurology", "Orthopedics", "Pediatrics"]
    ClaimType: Literal["Emergency", "Inpatient", "Outpatient", "Routine"]
    ClaimSubmissionMethod: Literal["Online", "Paper", "Phone"]
    ClaimAmount: float = Field(ge=0, le=1e9)
    ClaimDate: str
    Cluster: int = Field(ge=0, le=3)
    india_metadata: Optional[IndiaMetadata] = None
    feature_track: Literal["both", "baseline", "intake"] = "both"
    decision_provider: Literal["auto", "openrouter", "heuristic"] = "heuristic"
    decision_model_id: Optional[str] = Field(default=None, min_length=2, max_length=120)
    decision_allow_backup: bool = False
    decision_focus: Literal["screening", "disagreement", "missing_evidence"] = "screening"
    decision_temperature: Optional[float] = Field(default=None, ge=0.0, le=1.5)
    reviewer_note: Optional[str] = Field(default=None, max_length=500)
    agent_reasoning: Literal["local", "gemini"] = "local"
    custom_openrouter_key: Optional[str] = Field(default=None, max_length=512, repr=False)

    @field_validator("decision_model_id", "reviewer_note", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("ClaimDate")
    @classmethod
    def validate_claim_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("ClaimDate must be a valid YYYY-MM-DD date") from exc
        if not 1900 <= parsed.year <= 2100:
            raise ValueError("ClaimDate must be between 1900 and 2100")
        return parsed.isoformat()


class BatchClaimInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    user_id: int = Field(default=1, description="Ignored; the signed-in account is used")
    claims: List[Dict[str, Any]] = Field(default_factory=list, max_length=1000, description="At most 1000 claim dictionaries")
    custom_openrouter_key: Optional[str] = Field(default=None, max_length=512, repr=False)


class CustomDecisionInput(ClaimInput):
    """Body of ``POST /api/decision/custom``: a claim plus the exact cloud model to ask."""
    decision_provider: Literal["auto", "openrouter", "heuristic"] = "openrouter"
    claim_id: Optional[int] = Field(default=None, ge=1, description="Attach the answer to one of your saved claims")
    decision_evidence_scope: Literal["quick", "investigation"] = "quick"


DECISION_ONLY_FIELDS = ("user_id", "custom_openrouter_key", "feature_track", "decision_provider",
                        "decision_model_id", "decision_temperature", "reviewer_note", "claim_id",
                        "decision_evidence_scope", "decision_focus", "decision_allow_backup", "agent_reasoning")

SAVED_INTAKE_FIELDS = {
    "PatientAge": "patient_age", "PatientGender": "patient_gender",
    "PatientIncome": "patient_income", "PatientMaritalStatus": "patient_marital_status",
    "PatientEmploymentStatus": "patient_employment_status", "ProviderSpecialty": "provider_specialty",
    "ClaimType": "claim_type", "ClaimSubmissionMethod": "claim_submission_method",
    "ClaimAmount": "claim_amount", "ClaimDate": "claim_date", "Cluster": "cluster",
}


def split_claim_and_options(claim: BaseModel) -> tuple[Dict[str, Any], Dict[str, Any]]:
    """Separate the 11 clinical intake fields from request options."""
    data = claim.model_dump()
    options = {key: data.pop(key, None) for key in DECISION_ONLY_FIELDS}
    return data, options


def score_baseline_models(models: Dict[str, Any], feat_vec: np.ndarray) -> Dict[str, Dict[str, Any]]:
    """Run every loaded Approach 1 checkpoint on one 29-feature vector.

    SVM-style models without ``predict_proba`` are mapped through the logistic
    function of their decision score. The fixed 0.5 cut-off is a demonstration
    threshold, not a calibrated operating point.
    """
    results: Dict[str, Dict[str, Any]] = {}
    for name, model in models.items():
        t0 = time.perf_counter()
        p = float(classifier_scores(model, feat_vec)[0])
        pred = 1 if p >= 0.50 else 0
        results[name] = {
            'probability': round(p, 4), 'prediction': pred,
            'verdict': 'Fraud' if pred == 1 else 'Legitimate', 'threshold': 0.50,
            'latency_ms': round((time.perf_counter() - t0) * 1000.0, 3),
            'category': 'Deep Learning' if name == 'DenseMLP' else 'Classical ML',
            'model_version': f'{name}.joblib',
            'feature_count': int(feat_vec.shape[1]),
        }
    return results


def decision_stage_status(decision: Dict[str, Any]) -> str:
    """PASS = a cloud model answered; LOCAL = rules chosen; FALLBACK = cloud failed."""
    if decision.get("decision_source") in {"live_decisions", "live_llm"}:
        return "PASS"
    if decision.get("decision_source") in {"cached_decisions", "cached_llm"}:
        return "CACHED"
    return "LOCAL" if decision.get("requested_provider") == "heuristic" else "FALLBACK"


def authorize_claim_access(request: Request, claim: Dict[str, Any]) -> None:
    """Benchmark/sample claims are public; submitted claims are owner-only."""
    if int(claim.get("is_mock_sample") or 0) in (1, 2):
        return
    user = require_user(request)
    if claim.get("user_id") != user["id"]:
        raise HTTPException(status_code=403, detail="This claim belongs to another account.")


def evaluate_deep_learning_suite(claim_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Approach 2: Evaluates the submitted claim across 5 PyTorch Deep Learning architectures:
    MLP, Deep ResidualMLP, 1D CNN, TabTransformer, and Unsupervised Autoencoder anomaly detector.
    """
    try:
        from app.schemas.claims import ClaimInput as MLClaimInput
        from app.services.dl_service import predict_dl

        claim_date_str = str(claim_dict.get('ClaimDate', '2024-03-15'))[:10]
        claim = MLClaimInput(
            ClaimAmount=float(claim_dict.get('ClaimAmount', 1000.0)),
            ClaimDate=claim_date_str,
            PatientAge=int(claim_dict.get('PatientAge', 45)),
            PatientGender=str(claim_dict.get('PatientGender', 'F')),
            ProviderSpecialty=str(claim_dict.get('ProviderSpecialty', 'Cardiology')),
            PatientIncome=float(claim_dict.get('PatientIncome', 50000.0)),
            PatientMaritalStatus=str(claim_dict.get('PatientMaritalStatus', 'Married')),
            PatientEmploymentStatus=str(claim_dict.get('PatientEmploymentStatus', 'Employed')),
            ClaimType=str(claim_dict.get('ClaimType', 'Inpatient')),
            ClaimSubmissionMethod=str(claim_dict.get('ClaimSubmissionMethod', 'Online')),
            Cluster=int(claim_dict.get('Cluster', 1))
        )

        dl_models = ['MLP', 'ResidualMLP', 'CNN1D', 'TabTransformer', 'Autoencoder']
        results = {}
        probs = []
        unavailable = []
        for m in dl_models:
            t_model = time.perf_counter()
            try:
                res = predict_dl(claim, m)
                score = float(res.fraud_score)
                if not 0 <= score <= 1:
                    raise ValueError("Invalid score range")
            except Exception as exc:
                unavailable.append(m)
                logger.warning("DL checkpoint %s unavailable: %s", m, type(exc).__name__)
                continue
            if m != 'Autoencoder':
                probs.append(score)
            results[m] = {
                'model_name': res.model_name,
                'model_version': res.model_version,
                'feature_count': res.feature_count,
                'probability': round(score, 4),
                'prediction': res.prediction,
                'latency_ms': round((time.perf_counter() - t_model) * 1000.0, 3),
                'score_kind': 'normalized_reconstruction_error' if m == 'Autoencoder' else 'uncalibrated_model_score',
                'score_is_calibrated': bool(res.score_is_calibrated),
                'is_anomaly': (res.prediction == 'Fraud') if m == 'Autoencoder' else score >= 0.50
            }

        mean_dl_risk = float(np.mean(probs)) if probs else None
        return {
            "framework": "Approach 2: Tabular Deep Learning Suite (PyTorch)",
            "models": results,
            "unavailable_models": unavailable,
            "mean_dl_risk_pct": round(mean_dl_risk * 100.0, 1) if mean_dl_risk is not None else None,
            "dl_consensus_verdict": "Unavailable" if mean_dl_risk is None else "Fraud" if mean_dl_risk >= 0.50 else "Legitimate",
        }
    except Exception as e:
        logger.warning(f"Approach 2 DL Suite evaluation failed gracefully: {type(e).__name__}: {e}")
        # No substitute score: a missing DL result must not count as a 50 % vote.
        return {
            "framework": "Approach 2: Tabular Deep Learning Suite (PyTorch)",
            "models": {},
            "mean_dl_risk_pct": None,
            "dl_consensus_verdict": "Unavailable",
            "error": f"{type(e).__name__}: deep-learning checkpoints could not be evaluated"
        }


def dl_suite_status(suite: Dict[str, Any]) -> str:
    count = len(suite.get("models", {}))
    return "PASS" if count == 5 else "DEGRADED" if count else "UNAVAILABLE"


def evaluate_agentic_pipeline(
    claim_dict: Dict[str, Any],
    ml_results: Optional[Dict[str, Any]] = None,
    dl_suite: Optional[Dict[str, Any]] = None,
    intake_suite: Optional[Dict[str, Any]] = None,
    xai_explanation: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Approach 3: Executes the 7-Tool Multi-Agent Investigation & Consensus Graph
    (normalization, dual-regime ML+DL, deterministic policy rules, empirical 4,500-claim KNN,
    inter-model disagreement checks, and baseline-deviation XAI).
    """
    return run_agentic_investigation(
        claim_dict,
        ml_results=ml_results,
        dl_suite=dl_suite,
        intake_suite=intake_suite,
        xai_explanation=xai_explanation,
    )


@app.get("/", response_class=HTMLResponse)
def serve_home(request: Request):
    """Serves the primary interactive claims dashboard."""
    get_loaded_resources()
    logger.debug(f"Serving dashboard to {request.client.host if request.client else 'client'}")
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "privacy_notice_version": PRIVACY_NOTICE_VERSION,
            "openrouter_configured": bool(OPENROUTER_KEY_POOL),
            "decision_models": DECISION_MODELS,
            "gemini_model": GEMINI_MODEL,
            "portal_authenticated": resolve_current_user(request) is not None,
            "demo_login_available": demo_login_available(request),
        },
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/health")
def health_check():
    """Health check endpoint validating model availability and database status."""
    resources = get_loaded_resources()
    from src.database import get_connection
    with get_connection() as conn:
        conn.execute("SELECT 1").fetchone()
    return {
        "status": "online" if len(resources["models"]) == 6 else "degraded",
        "models_loaded": list(resources['models'].keys()),
        "preprocessor_ready": resources['preprocessor'] is not None,
        "features_count": len(resources['feature_names']) if resources['feature_names'] else 0,
        "database_connected": True,
        "worker_pid": os.getpid(),
        "runtime": sys.version.split()[0],
        "application": "student research prototype",
        "expected_models": 6,
    }


@app.get("/api/diagnostics/requests")
def get_request_log(request: Request):
    """Return only the signed-in reviewer's server timing metadata."""
    user = require_user(request)
    return {"items": read_telemetry(user['id'])}


@app.get("/api/decision/models")
def list_decision_models():
    """Return the Decision allowlist and the local key availability."""
    engine = get_loaded_resources().get('decision_model') or ClaimDecisionModel()
    from src.free_decision_catalogue import catalogue
    observed = catalogue()
    return {
        "providers": engine.configured_providers(),
        "openrouter_free_models": observed['models'],
        'catalogue': observed,
        "openrouter_catalogue_live": False,
        "openrouter_paid_allowed": False,
        "suggested_models": {"openrouter": list(DECISION_MODELS)},
        "note": "OpenRouter returns typed review signals. Local policy determines the recommendation.",
    }


@app.post('/api/decision/models/refresh')
def refresh_decision_models(request: Request):
    require_user(request)
    from src.free_decision_catalogue import catalogue
    result = list_decision_models()
    result['catalogue'] = catalogue(refresh=True)
    result['openrouter_free_models'] = result['catalogue']['models']
    return result


@app.get("/api/validation/latest")
def latest_validation():
    """Expose reproducible evidence, never invented 'live' benchmark numbers."""
    reports = {}
    for name in ("cross_paradigm_validation", "decision_provider_validation", "webapp_validation", "browser_validation", "live_system_validation"):
        path = APPROACH_ROOT / "evaluation" / f"{name}.json"
        reports[name] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    measured = reports.get("cross_paradigm_validation")
    if measured:
        for cohort in measured.get("cohorts", {}).values():
            cohort.pop("records", None)  # Full case evidence is downloadable on demand.
    return {"reports": reports, "note": "Internal dataset and synthetic billing tests; external clinical validation has not been performed."}


@app.get("/api/validation/evidence")
def download_validation_evidence():
    path = APPROACH_ROOT / "evaluation" / "cross_paradigm_validation.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Cross-paradigm benchmark has not been generated")
    return FileResponse(path, filename=path.name, media_type="application/json")


@app.get("/api/validation/workbook")
def workbook_validation():
    """Return aggregate holdout replay results and their checkpoint provenance."""
    path = EVALUATION_DIR / "workbook_replay.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The workbook replay has not been run yet.")
    return FileResponse(path, media_type="application/json")


@app.get("/api/deliverables/{artifact}")
def download_submission_artifact(artifact: str):
    allowed = {
        "report-docx": ROOT_PROJECT / "submission" / "deliverables" / "Project_Report.docx",
        "report-pdf": ROOT_PROJECT / "submission" / "deliverables" / "PROJECT_REPORT.pdf",
        "viva": ROOT_PROJECT / "documentation" / "modules" / "submission" / "deliverables" / "VIVA_VOCE_PREPARATION_GUIDE.md",
        "logbook": ROOT_PROJECT / "documentation" / "modules" / "submission" / "deliverables" / "PROJECT_LOGBOOK.md",
        "ppt": PRESENTATION,
    }
    if artifact == "status":
        return {
            "items": [
                {"key": key, "filename": path.name, "available": path.is_file()}
                for key, path in allowed.items()
            ]
        }
    if artifact not in allowed:
        raise HTTPException(status_code=404, detail="Unknown deliverable")
    path = allowed[artifact]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Deliverable has not been generated")
    return FileResponse(path, filename=path.name)


@app.get("/api/users")
def list_users(request: Request):
    """List the signed-in reviewer, or the demonstration directory on localhost."""
    user = require_user(request)
    reviewers = get_users() if demo_login_available(request) else [user]
    return [{k: u[k] for k in ("id", "username", "full_name", "role")} for u in reviewers]


@app.get("/api/claims/samples")
def get_sample_claims():
    """Returns curated representative claims for one-click UI evaluation."""
    samples = [
        {
            "id": "legit_routine",
            "name": "Routine pediatric visit",
            "description": "Routine pediatric checkup, normal claim amount, cluster 0.",
            "data": {
                "PatientAge": 8,
                "PatientGender": "M",
                "PatientIncome": 62000.0,
                "PatientMaritalStatus": "Single",
                "PatientEmploymentStatus": "Student",
                "ProviderSpecialty": "Pediatrics",
                "ClaimType": "Routine",
                "ClaimSubmissionMethod": "Online",
                "ClaimAmount": 380.0,
                "ClaimDate": "2024-04-10",
                "Cluster": 0
            }
        },
        {
            "id": "confirmed_fraud",
            "name": "High-amount inpatient claim",
            "description": "High-value inpatient claim from Cluster 1, disproportionate billing.",
            "data": {
                "PatientAge": 68,
                "PatientGender": "M",
                "PatientIncome": 28000.0,
                "PatientMaritalStatus": "Widowed",
                "PatientEmploymentStatus": "Retired",
                "ProviderSpecialty": "Cardiology",
                "ClaimType": "Inpatient",
                "ClaimSubmissionMethod": "Paper",
                "ClaimAmount": 24500.0,
                "ClaimDate": "2024-02-18",
                "Cluster": 1
            }
        },
        {
            "id": "subtle_outlier",
            "name": "Orthopedic billing anomaly",
            "description": "Outpatient orthopedics claim with inflated amount.",
            "data": {
                "PatientAge": 52,
                "PatientGender": "F",
                "PatientIncome": 48000.0,
                "PatientMaritalStatus": "Married",
                "PatientEmploymentStatus": "Employed",
                "ProviderSpecialty": "Orthopedics",
                "ClaimType": "Outpatient",
                "ClaimSubmissionMethod": "Phone",
                "ClaimAmount": 11800.0,
                "ClaimDate": "2023-11-05",
                "Cluster": 1
            }
        },
        {
            "id": "legit_emergency",
            "name": "Emergency neurology claim",
            "description": "Hospital emergency intervention with reasonable billing.",
            "data": {
                "PatientAge": 39,
                "PatientGender": "F",
                "PatientIncome": 75000.0,
                "PatientMaritalStatus": "Married",
                "PatientEmploymentStatus": "Employed",
                "ProviderSpecialty": "Neurology",
                "ClaimType": "Emergency",
                "ClaimSubmissionMethod": "Online",
                "ClaimAmount": 3200.0,
                "ClaimDate": "2024-01-22",
                "Cluster": 2
            }
        }
    ]
    routine = samples[0]['data']
    samples += [
        {'id': 'specialty_mismatch', 'name': 'Adult with pediatric specialty',
         'description': 'Tests how Agent K handles a specialty mismatch when the model scores are low.',
         'data': {**routine, 'PatientAge': 34, 'PatientGender': 'F', 'PatientIncome': 45000,
                  'PatientMaritalStatus': 'Married', 'PatientEmploymentStatus': 'Employed',
                  'ClaimType': 'Outpatient', 'ClaimSubmissionMethod': 'Phone', 'ClaimAmount': 6200,
                  'ClaimDate': '2024-07-06', 'Cluster': 2}},
        {'id': 'zero_values', 'name': 'Zero amount and income',
         'description': 'Checks that zero values stay finite through the pipeline.',
         'data': {**samples[-1]['data'], 'ClaimAmount': 0, 'PatientIncome': 0}},
    ]
    return samples


@app.get("/api/claims/recent")
def get_recent_claims_api(request: Request):
    """The signed-in user's own recent audited claims."""
    user = require_user(request)
    return get_recent_claims(limit=50, user_id=user["id"])


@app.get("/api/claims/{claim_id}")
def get_claim_details_api(claim_id: int, request: Request):
    """Complete claim record with model breakdown and audit history (owner or benchmark)."""
    details = get_claim_details(claim_id)
    if not details:
        raise HTTPException(status_code=404, detail="Claim record not found")
    authorize_claim_access(request, details)
    return details


@app.get("/api/claims/{claim_id}/log")
def get_claim_run_log(claim_id: int, request: Request):
    """Stored execution log (stage timings, provider attempts, agent tools) for one claim."""
    details = get_claim_details(claim_id)
    if not details:
        raise HTTPException(status_code=404, detail="Claim record not found")
    authorize_claim_access(request, details)
    audit = details.get("adjudication_audit") or {}
    return {"claim_id": claim_id, "claim_reference": details.get("claim_reference"),
            "verdict": audit.get("verdict"), "decision_source": audit.get("decision_source"),
            "model_used": audit.get("model_used"), "run_log": audit.get("run_log")}


@app.get("/api/benchmarks")
def get_benchmarks_api():
    """Serves cross-validation and comparative benchmark JSON."""
    bench_file = EVALUATION_DIR / 'benchmark_comparison.json'
    if bench_file.exists():
        with open(bench_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"message": "Run scripts/train_all_models.py to compile complete benchmarks."}


@app.get("/api/paper/pdf")
def download_paper_pdf():
    """Serves the generated publication-ready IEEE research paper PDF."""
    pdf_path = APPROACH_ROOT / "paper" / "IEEE_RESEARCH_PAPER.pdf"
    if not pdf_path.exists():
        from scripts.generate_paper_pdf import build_pdf
        build_pdf()
    logger.info("Serving IEEE research paper PDF download")
    return FileResponse(
        path=str(pdf_path),
        filename="IEEE_RESEARCH_PAPER_APPROACH_1.pdf",
        media_type="application/pdf"
    )


@app.get("/api/report/pdf")
def download_technical_report_pdf():
    """Serves the comprehensive institutional Technical Project Report PDF."""
    pdf_path = APPROACH_ROOT / "documentation" / "APPROACH_1_TECHNICAL_REPORT.pdf"
    if not pdf_path.exists():
        from scripts.generate_technical_report_pdf import build_technical_report
        build_technical_report()
    logger.info("Serving Comprehensive Technical Report PDF download")
    return FileResponse(
        path=str(pdf_path),
        filename="APPROACH_1_TECHNICAL_REPORT_IIIT_DHARWAD.pdf",
        media_type="application/pdf"
    )


@app.get("/api/paper/tex")
def download_paper_tex():
    """Serves the formal 2-column IEEEtran LaTeX source code."""
    tex_path = APPROACH_ROOT / "paper" / "ieee_paper.tex"
    if not tex_path.exists():
        raise HTTPException(status_code=404, detail="LaTeX source not found")
    logger.info("Serving IEEE paper LaTeX source download")
    return FileResponse(
        path=str(tex_path),
        filename="ieee_paper_approach_1.tex",
        media_type="text/plain"
    )


@app.get("/api/figures/{fig_name}")
def get_figure(fig_name: str):
    """Serves high-resolution paper figures dynamically (basename only: no path traversal)."""
    fig_path = APPROACH_ROOT / "paper" / "figures" / os.path.basename(fig_name)
    if not fig_path.is_file() or fig_path.suffix.lower() != ".png":
        raise HTTPException(status_code=404, detail="Figure not found")
    return FileResponse(path=str(fig_path), media_type="image/png")


@app.get("/api/deep-learning/summary")
def get_dl_summary_endpoint():
    """Serves Approach 2 PyTorch Deep Learning metrics, MLP epoch curve, and evaluation figures."""
    return get_dl_laboratory_summary()


@app.get("/api/figures/dl/{fig_name}")
def get_dl_figure(fig_name: str):
    """Serves PyTorch Deep Learning diagnostic evaluation figures dynamically."""
    safe_name = os.path.basename(fig_name)
    fig_path = ROOT_PROJECT / "Approch-2-DL" / "evaluation" / safe_name
    if not fig_path.exists():
        raise HTTPException(status_code=404, detail="DL Figure not found")
    return FileResponse(path=str(fig_path), media_type="image/png")


@app.get("/api/experiments/matrix")
def get_experiments_matrix_endpoint():
    """Serves the complete 32-row 4-Regime Experiment Matrix across Approaches 1 & 2."""
    return get_four_regime_matrix()


def agent_synthesis_stages(investigation, engine):
    """Attach advisory text and provider provenance to the measured Agent K trace."""
    synthesis = engine.synthesize_investigation(investigation)
    investigation['synthesis'] = synthesis
    stages = [{
        'stage': f"Agent K · {attempt['provider']} attempt {index}",
        'status': 'PASS' if attempt['status'] == 'valid' else 'FAILED',
        'latency_ms': attempt['latency_ms'],
        'detail': f"{attempt.get('actual_model') or attempt['requested_model']} · HTTP {attempt.get('http_status', 'unavailable')}"
                  + (f" · {attempt['failure_reason']}" if attempt.get('failure_reason') else ''),
    } for index, attempt in enumerate(synthesis['provider_attempts'], 1)]
    stages.append({'stage': 'Agent K synthesis', 'status': decision_stage_status(synthesis),
                   'latency_ms': round(synthesis['latency_seconds'] * 1000, 3),
                   'detail': synthesis['model_used'] + (f" · {synthesis['provider_fallback_reason']}"
                                                       if synthesis.get('provider_fallback_reason') else '')})
    return stages


def measure_claim_investigation(claim_dict, reasoning='local'):
    """Measure ML, DL, intake and Agent K evidence without writing an audit."""
    resources = get_loaded_resources()
    prep = resources["preprocessor"]
    models = resources["models"]
    feature_names = resources["feature_names"]
    baseline = resources["baseline_vector"]
    if prep is None or not models:
        raise HTTPException(status_code=500, detail="Models or preprocessor not loaded.")

    t0 = time.perf_counter()
    feat_vec = transform_single_claim(claim_dict, preprocessor=prep)
    ml_results = score_baseline_models(models, feat_vec)
    ml_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    best_explainer = models.get("RandomForest") or models.get("XGBoost") or list(models.values())[0]
    xai_explanation = explain_single_claim(
        claim_vector=feat_vec,
        feature_names=feature_names,
        baseline_vector=baseline if baseline is not None else np.zeros_like(feat_vec),
        model=best_explainer,
        top_k=5,
    )
    xai_ms = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    dl_suite = evaluate_deep_learning_suite(claim_dict)
    dl_ms = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    intake_suite = evaluate_intake_suite(claim_dict)
    intake_ms = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    investigation = run_agentic_investigation(
        claim_dict,
        ml_results=ml_results,
        dl_suite=dl_suite,
        intake_suite=intake_suite,
        xai_explanation=xai_explanation,
    )
    agentic_ms = (time.perf_counter() - t0) * 1000.0
    tools = investigation.get("agent_tools", [])
    stages = [
        {"stage": "Approach 1 · 6 checkpoints", "status": "PASS", "latency_ms": round(ml_ms, 3),
         "detail": f"{len(ml_results)} baseline-29 model scores"},
        {"stage": "XAI sensitivity", "status": "PASS", "latency_ms": round(xai_ms, 3), "detail": xai_explanation.get("method")},
        {"stage": "Approach 2 · PyTorch DL", "status": dl_suite_status(dl_suite),
         "latency_ms": round(dl_ms, 3), "detail": f"{len(dl_suite.get('models', {}))}/5 networks"},
        {"stage": "Cluster-free intake suite", "status": "PASS" if intake_suite.get("ready") else "UNAVAILABLE",
         "latency_ms": round(intake_ms, 3), "detail": "28-feature ML + DL checkpoints"},
    ] + [
        {"stage": f"Agent tool · {t['tool']}", "status": "PASS" if t.get("status") == "SUCCESS" else t.get("status", "UNKNOWN"),
         "latency_ms": t.get("latency_ms", 0.0), "detail": t.get("summary", "")[:220]}
        for t in tools
    ] + [
        {"stage": "Agent K consensus", "status": "DEGRADED" if any(t['status'] != 'SUCCESS' for t in tools) else "PASS",
         "latency_ms": round(agentic_ms, 3),
         "detail": f"{investigation['review_route']} · {investigation['review_reason']}"},
    ]
    if reasoning == 'gemini':
        stages.extend(agent_synthesis_stages(investigation, resources['decision_model']))
    return {
        "ml_evaluations": ml_results,
        "dl_evaluations": dl_suite,
        "intake_evaluations": intake_suite,
        "xai_explanation": xai_explanation,
        "investigation": investigation,
        "stages": stages,
    }


@app.post("/api/agentic/investigate")
def agentic_investigate_endpoint(claim: ClaimInput, request: Request):
    """Run the read-only Approach 3 workflow and return each measured tool stage."""
    require_user(request)
    started = time.perf_counter()
    claim_dict, options = split_claim_and_options(claim)
    evidence = measure_claim_investigation(claim_dict, options['agent_reasoning'])
    stages = evidence.pop("stages")
    return {
        "success": True, "request_id": request.state.request_id, "claim": claim_dict, **evidence,
        "telemetry": {"run_type": "agentic_investigation", "stages": stages,
                      "total_latency_ms": round((time.perf_counter() - started) * 1000.0, 2)},
    }


def decision_signals(intake_suite, dl_suite, agentic_pipeline):
    """Select numeric signals suitable for the provider evidence allowlist."""
    return {
        'intake_tree_risk_pct': intake_suite.get('intake_tree_consensus_pct'),
        'supervised_dl_risk_pct': dl_suite.get('mean_dl_risk_pct'),
        'agentic_risk_pct': agentic_pipeline.get('agentic_risk_pct'),
        'rule_hits': agentic_pipeline.get('policy_rules', {}).get('triggered_count'),
    }


@app.post("/api/simulate")
def simulate_claim(claim: ClaimInput, request: Request):
    """Real read-only model inference for the what-if control; no linear mock curve."""
    require_user(request)
    resources = get_loaded_resources()
    claim_dict, _ = split_claim_and_options(claim)
    vector = transform_single_claim(claim_dict, resources["preprocessor"])
    from scipy.special import expit
    scores = {
        name: float(classifier_scores(model, vector)[0])
        for name, model in resources["models"].items()
    }
    risk = float(np.mean(list(scores.values())))
    return {"success": True, "consensus_risk": risk, "verdict": "Fraud" if risk >= .5 else "Legitimate", "model_scores": scores, "method": "six_model_inference"}


@app.get("/api/dataset/summary")
@lru_cache(maxsize=1)
def dataset_summary():
    """Descriptive full-file statistics, not training evidence or clinical norms."""
    from src.config import RAW_DATA_PATH
    import hashlib
    frame = pd.read_excel(RAW_DATA_PATH)
    medians = frame.groupby(["ProviderSpecialty", "ClaimType"])["ClaimAmount"].median()
    return {"rows": len(frame), "columns": list(frame.columns),
            "class_counts": {str(k): int(v) for k, v in frame["ClaimLegitimacy"].value_counts().items()},
            "sha256": hashlib.sha256(RAW_DATA_PATH.read_bytes()).hexdigest(),
            "missing_cells": int(frame.isna().sum().sum()),
            "specialty_type_medians": {f"{a}|{b}": float(value) for (a, b), value in medians.items()},
            "note": "Descriptive dataset median, not a validated clinical billing norm"}


@app.get("/api/docs/catalog")
def get_docs_catalog_endpoint():
    """Lists all platform specifications, project reports, and approach docs."""
    return {"items": get_documentation_catalog()}


@app.get("/api/docs/view")
def read_doc_endpoint(doc_key: str):
    """Reads and returns formatted documentation content by key."""
    try:
        return read_documentation_item(doc_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/deliverables/ppt")
def download_presentation_pptx():
    """Serve the current defense deck."""
    ppt_path = PRESENTATION
    if not ppt_path.exists():
        raise HTTPException(status_code=404, detail="Presentation.pptx not found")
    return FileResponse(
        path=str(ppt_path),
        filename="Healthcare_Claim_Fraud_Detection_Presentation.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


@app.get("/api/benchmark/all")
def get_benchmark_cases_endpoint():
    """Serves all 100 benchmark test cases with ground-truth and adjudication audit."""
    from src.database import get_all_benchmark_claims
    claims = get_all_benchmark_claims()
    return claims


def get_billing_statement(claim_id, request):
    claim = get_claim_details(claim_id)
    if not claim or not claim.get("billing_pdf_path"):
        raise HTTPException(status_code=404, detail="Billing statement PDF not found for this claim")
    authorize_claim_access(request, claim)
    pdf_path = (APPROACH_ROOT / claim["billing_pdf_path"]).resolve()
    if not pdf_path.is_relative_to((APPROACH_ROOT / "database").resolve()) or not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="Billing statement file missing on disk")
    return claim, pdf_path


@app.get("/api/benchmark/bills/{claim_id}/preview")
def preview_billing_statement(claim_id: str, request: Request):
    claim, path = get_billing_statement(claim_id, request)
    return pdf_metadata(f"Hospital statement · {claim['claim_reference']}", path)


@app.get("/api/benchmark/bills/{claim_id}/preview/page/{number}")
def preview_billing_page(claim_id: str, number: int, request: Request):
    claim, path = get_billing_statement(claim_id, request)
    return pdf_page_response(path, number, private=not bool(claim.get("is_mock_sample")))


@app.get("/api/benchmark/bills/{claim_id}")
def download_claim_billing_pdf(claim_id: str, request: Request, format: Optional[str] = None, currency: Optional[str] = None):
    """Serve the billing PDF or its parsed JSON."""
    claim, pdf_path = get_billing_statement(claim_id, request)

    if currency is not None:
        if currency != 'INR':
            raise HTTPException(status_code=422, detail='Only the INR display-copy currency is supported')
        from src.india_billing import inr_bill
        data, variant_path = inr_bill(claim, pdf_path)
        if format == 'json' or 'application/json' in request.headers.get('accept', ''):
            return JSONResponse(data, headers={'Cache-Control': 'private, no-store'})
        return FileResponse(variant_path, filename=variant_path.name, media_type='application/pdf',
                            headers={'Cache-Control': 'private, no-store', 'X-Amount-Currency': 'INR'})

    # If JSON is explicitly requested via query parameter or Accept header
    accept_hdr = request.headers.get("accept", "")
    if format == "json" or "application/json" in accept_hdr:
        import hashlib
        from src.billing_pdf_generator import HOSPITAL_PROVIDERS, PROCEDURE_CATALOG

        spec = claim.get("provider_specialty", "General Practice")
        prov = HOSPITAL_PROVIDERS.get(spec, HOSPITAL_PROVIDERS["General Practice"])
        procedures = PROCEDURE_CATALOG.get(spec, PROCEDURE_CATALOG["General Practice"])
        amt = float(claim.get("claim_amount", 0.0))
        is_fraud = int(claim.get("ground_truth_label", 0)) == 1

        p1 = procedures[0]
        p2 = procedures[min(1, len(procedures) - 1)]
        if amt > 10000:
            p_major = procedures[-1]
            line_items = [
                {"cpt_code": p_major[0], "description": p_major[1], "quantity": 1, "unit_price": round(amt * 0.85, 2), "total": round(amt * 0.85, 2)},
                {"cpt_code": p1[0], "description": f"Ancillary: {p1[1]}", "quantity": 1, "unit_price": round(amt * 0.15, 2), "total": round(amt * 0.15, 2)}
            ]
        else:
            scale = amt / max(p1[2] + p2[2], 1.0)
            line_items = [
                {"cpt_code": p1[0], "description": p1[1], "quantity": 1, "unit_price": round(p1[2] * scale, 2), "total": round(p1[2] * scale, 2)},
                {"cpt_code": p2[0], "description": p2[1], "quantity": 1, "unit_price": round(p2[2] * scale, 2), "total": round(p2[2] * scale, 2)}
            ]

        icd_map = {
            "Cardiology": ("I25.10", "Atherosclerotic heart disease without angina"),
            "Pediatrics": ("J02.9", "Acute pharyngitis, unspecified"),
            "Orthopedics": ("M23.22", "Derangement of meniscus due to old tear"),
            "Oncology": ("C34.90", "Malignant neoplasm of unspecified part of bronchus"),
            "General Practice": ("Z00.00", "General adult medical examination without abnormal findings")
        }
        icd_code, diag = icd_map.get(spec, ("Z00.00", "Routine medical examination"))
        file_bytes = pdf_path.read_bytes()
        tamper_hash = hashlib.sha256(file_bytes).hexdigest()

        return {
            "claim_id": claim["id"],
            "claim_reference": claim["claim_reference"],
            "hospital_name": claim.get("hospital_name") or prov["name"],
            "patient_name": claim.get("patient_name") or "Patient Record",
            "admission_date": claim.get("claim_date", "2024-03-15"),
            "discharge_date": claim.get("claim_date", "2024-03-16"),
            "diagnosis_primary": diag,
            "icd10_code": icd_code,
            "line_items": line_items,
            "total_billed": round(amt, 2),
            "tamper_hash": tamper_hash,
            "is_flagged": is_fraud,
            "anomaly_notes": [
                "Illustrative allocation of the tabular total, not extracted source line items.",
                "Benchmark labels are study annotations, not document verification findings.",
                "The checksum identifies archived bytes; issuer authenticity was not assessed."
            ]
        }

    return FileResponse(
        path=str(pdf_path),
        filename=os.path.basename(str(pdf_path)),
        media_type="application/pdf"
    )


@app.get("/api/benchmark/bills/{claim_id}/verify")
def verify_claim_billing_pdf(claim_id: str, request: Request):
    """
    Bi-modal verification: parses attached hospital statement PDF and cross-validates
    charges, service dates, patient demographics, and clinical specialty against tabular claim.
    """
    from src.document_verifier import DocumentVerifier
    claim, pdf_path = get_billing_statement(claim_id, request)
    verifier = DocumentVerifier()
    return verifier.verify_claim_against_document(claim, pdf_path)


def get_authorized_dossier_claim(claim_id: int, request: Request):
    claim = get_claim_details(claim_id)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim record not found in audit ledger.")
    authorize_claim_access(request, claim)
    return claim


@app.get("/api/claims/{claim_id}/dossier/preview")
@app.get("/api/claims/{claim_id}/dossier/preview/page/{number}")
def preview_dossier(claim_id: int, request: Request, number: Optional[int] = None):
    from src.dossier_generator import generate_claim_dossier_pdf
    claim = get_authorized_dossier_claim(claim_id, request)
    with TemporaryDirectory(prefix="claim-preview-") as directory:
        path = generate_claim_dossier_pdf(claim, Path(directory) / "dossier.pdf")
        if number is None:
            return JSONResponse(pdf_metadata(f"Claim dossier · {claim['claim_reference']}", path),
                                headers={"Cache-Control": "private, no-store"})
        return pdf_page_response(path, number, private=True)


@app.get("/api/claims/{claim_id}/dossier")
def download_claim_dossier_pdf_endpoint(claim_id: int, request: Request):
    """Export a benchmark or reviewer-owned dossier as a PDF."""
    from src.dossier_generator import generate_claim_dossier_pdf

    claim = get_authorized_dossier_claim(claim_id, request)
    directory = TemporaryDirectory(prefix='hf-review-download-')
    try:
        pdf_path = generate_claim_dossier_pdf(claim, Path(directory.name)/'review.pdf')
    except Exception:
        directory.cleanup()
        raise
    ref = claim.get("claim_reference", f"claim_{claim_id}")
    from src.atomic_output import filename_token
    return FileResponse(
        path=str(pdf_path),
        filename=f"CLAIM_REVIEW_{filename_token(ref)}.pdf",
        media_type="application/pdf",
        headers={'Cache-Control':'private, no-store'},
        background=BackgroundTask(directory.cleanup),
    )


@app.post("/api/bills/parse-upload")
async def parse_uploaded_statement_pdf(request: Request, file: UploadFile = File(...)):
    """
    Ingests an uploaded hospital billing statement PDF, extracts clinical entities,
    and returns parsed fields to auto-populate the interactive claim intake form.
    """
    require_user(request)
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Uploaded file must be a PDF document.")

    try:
        content = await file.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="PDF must be at most 10 MB")
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="File content is not a PDF")
        from src.document_verifier import DocumentVerifier
        verifier = DocumentVerifier()
        text = verifier.extract_statement_text(content)
        fields = verifier.parse_statement_fields(text)
        return {
            "success": True,
            "filename": file.filename,
            "size_bytes": len(content),
            "extracted_fields": fields,
            "preview_snippet": text[:400]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error parsing uploaded statement PDF: {e}")
        raise HTTPException(status_code=400, detail="PDF could not be parsed; upload a readable, unencrypted statement")


@app.get("/api/batch/sample-portfolio")
def get_sample_portfolio_endpoint():
    """
    Returns a curated set of 20 diverse clinical claims from the benchmark database
    (10 legitimate, 10 fraud) for one-click batch triage evaluation.
    """
    from src.database import get_all_benchmark_claims
    benchmarks = get_all_benchmark_claims(include_indian=False)
    legit = [c for c in benchmarks if c.get("ground_truth_label") == 0][:10]
    fraud = [c for c in benchmarks if c.get("ground_truth_label") == 1][:10]
    return [
        {
            "claim_id": claim["id"],
            "claim_reference": claim["claim_reference"],
            **{field: claim[column] for field, column in SAVED_INTAKE_FIELDS.items()},
            "ground_truth": "Legitimate" if claim["ground_truth_label"] == 0 else "Fraud",
        }
        for claim in legit + fraud
    ]


@app.post("/api/batch/evaluate")
def evaluate_batch_endpoint(payload: BatchClaimInput, request: Request):
    """
    High-throughput batch claim evaluation service:
    1. Transforms N claims into a (N, 29) feature matrix in one vectorized operation.
    2. Runs inference across all 6 ML/DL models simultaneously.
    3. Computes ensemble consensus risk score and verdict for every claim.
    4. Aggregates portfolio metrics: total volume, fraud exposure prevented, and turnaround latency.
    """
    require_user(request)
    t_start = time.perf_counter()
    claims = payload.claims
    if not claims:
        raise HTTPException(status_code=400, detail="Claims list cannot be empty.")
    clean_claims = []
    for index, row in enumerate(claims):
        clinical = {key: value for key, value in row.items() if key in ClaimInput.model_fields}
        try:
            checked = ClaimInput.model_validate(clinical).model_dump()
        except ValidationError as exc:
            errors = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]}
                      for e in exc.errors(include_input=False, include_context=False)]
            raise HTTPException(status_code=422, detail={"row": index + 1, "errors": errors})
        clean_claims.append({**row, **checked})
    claims = clean_claims

    resources = get_loaded_resources()
    prep = resources['preprocessor']
    models = resources['models']

    if prep is None or not models:
        raise HTTPException(status_code=500, detail="Models or preprocessor not loaded.")

    # Vectorized feature transformation
    t_prep0 = time.perf_counter()
    feat_matrix = transform_batch_claims(claims, preprocessor=prep)
    prep_ms = (time.perf_counter() - t_prep0) * 1000.0

    # Model batch predictions
    t_inf0 = time.perf_counter()
    from scipy.special import expit
    model_probs = {}
    for name, model in models.items():
        model_probs[name] = classifier_scores(model, feat_matrix)
    if not model_probs:
        raise InferenceIntegrityError('No batch model evidence available')

    # Average consensus across all models
    consensus_matrix = np.column_stack(list(model_probs.values()))
    consensus_risks = np.mean(consensus_matrix, axis=1)
    inf_ms = (time.perf_counter() - t_inf0) * 1000.0

    adjudicated = []
    total_billed = 0.0
    fraud_exposure = 0.0
    approved_count = 0
    audit_count = 0
    rejected_count = 0

    for i, c in enumerate(claims):
        risk = float(consensus_risks[i])
        amt = float(c.get("ClaimAmount", 0.0))
        inc = float(c.get("PatientIncome", 1.0) or 1.0)
        ratio = round((amt / inc) * 100.0, 1) if inc > 0 else 0.0
        total_billed += amt

        if risk >= 0.65:
            verdict = "HIGH-RISK REVIEW"
            verdict_desc = "High Fraud Risk"
            verdict_class = "rejected"
            fraud_exposure += amt
            rejected_count += 1
        elif risk >= 0.25:
            verdict = "MANUAL REVIEW"
            verdict_desc = "Clinical / Financial Audit Required"
            verdict_class = "audit"
            fraud_exposure += (amt * 0.5)
            audit_count += 1
        else:
            verdict = "APPROVED"
            verdict_desc = "Low-risk recommendation; reviewer confirmation required"
            verdict_class = "approved"
            approved_count += 1

        flags = []
        if ratio > 20.0:
            flags.append(f"Elevated income ratio ({ratio}%)")
        if amt > 15000:
            flags.append(f"High claim amount (${amt:,.0f})")
        if not flags:
            flags.append("No amount-based review flags")

        adjudicated.append({
            "index": i + 1,
            "claim_reference": c.get("claim_reference", f"BATCH-CLM-{i+1:03d}"),
            "claim_id": c.get("claim_id"),
            "PatientAge": c.get("PatientAge"),
            "PatientGender": c.get("PatientGender"),
            "ProviderSpecialty": c.get("ProviderSpecialty"),
            "ClaimType": c.get("ClaimType"),
            "ClaimAmount": amt,
            "PatientIncome": inc,
            "income_ratio_pct": ratio,
            "consensus_risk_pct": round(risk * 100.0, 1),
            "verdict": verdict,
            "verdict_desc": verdict_desc,
            "verdict_class": verdict_class,
            "primary_flag": "; ".join(flags),
            "ground_truth": c.get("ground_truth", "Unknown")
        })

    total_elapsed_ms = (time.perf_counter() - t_start) * 1000.0
    throughput = round(len(claims) / (total_elapsed_ms / 1000.0), 1) if total_elapsed_ms > 0 else 0.0

    return {
        "success": True,
        "requires_human_review": True,
        "exposure_note": "Flagged billed amounts are simulated exposure, not proven fraud or savings.",
        "summary": {
            "total_claims": len(claims),
            "total_billed_volume": round(total_billed, 2),
            "flagged_fraud_exposure": round(fraud_exposure, 2),
            "approved_count": approved_count,
            "manual_audit_count": audit_count,
            "rejected_count": rejected_count,
            "clean_approval_rate_pct": round((approved_count / len(claims)) * 100.0, 1) if claims else 0.0,
            "average_risk_pct": round(float(np.mean(consensus_risks) * 100.0), 1) if claims else 0.0,
            "prep_latency_ms": round(prep_ms, 2),
            "inference_latency_ms": round(inf_ms, 2),
            "total_latency_ms": round(total_elapsed_ms, 2),
            "throughput_claims_per_sec": throughput
        },
        "adjudicated_claims": adjudicated,
        "telemetry": {"run_type": "batch_triage", "total_latency_ms": round(total_elapsed_ms, 2), "stages": [
            {"stage": "Row validation & vectorised preprocessing", "status": "PASS", "latency_ms": round(prep_ms, 3),
             "detail": f"{len(claims)} rows -> {feat_matrix.shape[1]}-feature matrix"},
            {"stage": "Six-checkpoint batch inference", "status": "PASS", "latency_ms": round(inf_ms, 3),
             "detail": f"{len(model_probs)} models; {throughput} claims/s end to end"},
            {"stage": "Portfolio triage summary", "status": "PASS",
             "latency_ms": round(total_elapsed_ms - prep_ms - inf_ms, 3),
             "detail": f"{approved_count} approve / {audit_count} manual / {rejected_count} high-risk"},
        ]},
    }


@app.post("/api/batch/upload-evaluate")
async def batch_upload_evaluate_endpoint(request: Request, file: UploadFile = File(...)):
    """
    Ingests an uploaded CSV file containing claims, parses rows, and runs batch triage.
    """
    require_user(request)
    if not file.filename or not (file.filename.lower().endswith(".csv") or file.filename.lower().endswith(".xlsx")):
        raise HTTPException(status_code=400, detail="Uploaded file must be a CSV or XLSX spreadsheet.")

    try:
        content = await file.read(10 * 1024 * 1024 + 1)
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Spreadsheet must be at most 10 MB")
        import io
        if file.filename.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))

        claims = df.to_dict(orient="records")
        payload = BatchClaimInput(claims=claims)
        from starlette.concurrency import run_in_threadpool
        # Model inference is CPU-bound; keep it off the event loop.
        return await run_in_threadpool(evaluate_batch_endpoint, payload, request)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch upload evaluation: {e}")
        raise HTTPException(status_code=400, detail="Spreadsheet could not be parsed; check the supplied columns and values")


@app.post("/api/decision/custom")
def custom_decision_call(claim: CustomDecisionInput, request: Request):
    """Run a bounded Decision question and optionally attach the audit to a saved claim."""
    user = require_user(request)
    started = time.perf_counter()
    claim_dict, options = split_claim_and_options(claim)
    provider = options["decision_provider"] or "openrouter"
    model_id = options["decision_model_id"]
    if model_id:
        problem = validate_model_override("openrouter" if provider == "auto" else provider, model_id)
        if problem:
            raise HTTPException(status_code=422, detail=problem)
    target_claim = None
    if options["claim_id"]:
        target_claim = get_claim_details(options["claim_id"])
        if not target_claim:
            raise HTTPException(status_code=404, detail="Claim record not found")
        if target_claim.get("user_id") != user["id"] or int(target_claim.get("is_mock_sample") or 0) != 0:
            raise HTTPException(status_code=403, detail="You can only attach decisions to your own submitted claims.")
        if any(claim_dict[field] != target_claim[column] for field, column in SAVED_INTAKE_FIELDS.items()):
            raise HTTPException(status_code=409, detail="Claim inputs changed. Evaluate the edited claim before attaching a decision to it.")

    resources = get_loaded_resources()
    scope = options['decision_evidence_scope']
    upstream = None
    investigation = None
    method_evidence = None
    if scope == 'investigation':
        measured = measure_claim_investigation(claim_dict, options['agent_reasoning'])
        ml_results = measured['ml_evaluations']
        xai_explanation = measured['xai_explanation']
        stages = measured['stages']
        investigation = measured['investigation']
        method_evidence = {key: measured[key] for key in ('intake_evaluations','dl_evaluations','investigation')}
        upstream = decision_signals(measured['intake_evaluations'], measured['dl_evaluations'], investigation)
    else:
        t0 = time.perf_counter()
        feat_vec = transform_single_claim(claim_dict, preprocessor=resources['preprocessor'])
        ml_results = score_baseline_models(resources['models'], feat_vec)
        ml_ms = (time.perf_counter() - t0) * 1000.0
        t0 = time.perf_counter()
        baseline = resources['baseline_vector']
        xai_explanation = explain_single_claim(
            claim_vector=feat_vec, feature_names=resources['feature_names'],
            baseline_vector=baseline if baseline is not None else np.zeros_like(feat_vec),
            model=resources['models'].get('RandomForest') or next(iter(resources['models'].values())), top_k=5)
        stages = [
            {'stage': 'Approach 1 · 6 checkpoints', 'status': 'PASS', 'latency_ms': round(ml_ms, 3),
             'detail': f'{len(ml_results)} baseline-29 model scores'},
            {'stage': 'XAI sensitivity', 'status': 'PASS', 'latency_ms': round((time.perf_counter() - t0) * 1000, 3),
             'detail': xai_explanation.get('method')},
        ]

    engine = (ClaimDecisionModel(api_key=options["custom_openrouter_key"]) if options["custom_openrouter_key"]
              else resources.get('decision_model') or ClaimDecisionModel())
    t0 = time.perf_counter()
    decision = engine.evaluate_claim(
        claim_dict, ml_results, xai_explanation, preferred_provider=provider,
        model_override=model_id, extra_evidence=upstream, decision_focus=options["decision_focus"],
        allow_backup=options["decision_allow_backup"])
    decision_ms = (time.perf_counter() - t0) * 1000.0
    t0 = time.perf_counter()
    handoff = build_review_handoff(decision, investigation)
    handoff_ms = (time.perf_counter() - t0) * 1000.0

    stages += [
        {"stage": f"{a['provider']} attempt {index}",
         "status": {"valid": "PASS", "cached": "CACHED", "skipped": "SKIPPED"}.get(a.get("status"), "FAILED"),
         "latency_ms": a.get("latency_ms", 0.0),
         "detail": f"{a.get('actual_model') or a.get('requested_model')} · HTTP {a.get('http_status', '-')}"
                   + (f" · {a['failure_reason']}" if a.get("failure_reason") else "")
                   + (f" · Retry after {a['retry_after_seconds']} s" if a.get("retry_after_seconds") else "")}
        for index, a in enumerate(decision.get("provider_attempts", []), start=1)
    ] + [
        {"stage": "Decision model", "status": decision_stage_status(decision), "latency_ms": round(decision_ms, 3),
         "detail": decision.get("engine", "") + (f" · {decision['provider_fallback_reason']}"
                                                 if decision.get("provider_fallback_reason") else "")},
        {"stage": "Review handoff", "status": "PASS", "latency_ms": round(handoff_ms, 3),
         "detail": f"{handoff['route']} · {handoff['reason']}"},
    ]
    run_log = {"run_type": "custom_decision", "request_id": getattr(request.state, "request_id", None),
               "stages": stages, "provider_attempts": decision.get("provider_attempts", []),
               "decision_source": decision.get("decision_source"), "evidence_scope": scope,
               "additional_evidence": upstream, "review_handoff": handoff}
    if target_claim:
        save_adjudication_audit(target_claim["id"], decision, xai_explanation, run_log=run_log)
    logger.info("[POST /api/decision/custom] user=%s provider=%s model=%s source=%s latency=%.0fms",
                user["id"], provider, model_id or "default", decision.get("decision_source"), decision_ms)
    return {
        "success": True,
        "request_id": getattr(request.state, "request_id", uuid4().hex[:12]),
        "saved_to_claim_id": target_claim["id"] if target_claim else None,
        "request_binding": decision_request_binding(claim_dict, options),
        "evidence_scope": scope,
        "additional_evidence": upstream,
        "method_evidence": method_evidence,
        "ml_evaluations": ml_results,
        "xai_explanation": xai_explanation,
        "decision_audit": decision,
        "review_handoff": handoff,
        "telemetry": {"run_type": "custom_decision", "stages": stages,
                      "total_latency_ms": round((time.perf_counter() - started) * 1000.0, 2),
                      "decision_source": decision.get("decision_source")},
    }


@app.post("/api/evaluate")
def evaluate_claim_endpoint(claim: ClaimInput, request: Request):
    """
    Synchronously evaluates a submitted insurance claim for the signed-in user:
    1. Preprocessing: Standardizes numerics and encodes categoricals into 29-feature vector.
    2. Model Inference: Executes 6 ML/DL models with microsecond latency tracking.
    3. Explainability: Computes local XAI feature attribution waterfall.
    4. Adjudication: Triggers LLM Reasoning Agent (with failover to Clinical Heuristic Engine).
    5. Persistence: Logs claim, evaluations, audit verdict and the run log to SQLite.

    Runs in Starlette threadpool worker to avoid blocking the Uvicorn event loop.
    """
    authed_user = require_user(request)
    t_start = time.perf_counter()
    resources = get_loaded_resources()
    prep = resources['preprocessor']
    models = resources['models']
    feature_names = resources['feature_names']
    baseline = resources['baseline_vector']

    if prep is None or not models:
        logger.error("Preprocessing transformer or models not loaded in memory")
        raise HTTPException(status_code=500, detail="Models or preprocessor not loaded.")

    claim_dict, options = split_claim_and_options(claim)
    # The account comes from the session cookie; a client-sent user_id is ignored.
    user_id = authed_user['id']
    custom_key = options['custom_openrouter_key']
    feature_track = str(options['feature_track'] or 'both').lower()
    decision_provider = str(options['decision_provider'] or 'heuristic').lower()
    decision_model_id = options['decision_model_id']
    if decision_model_id:
        problem = validate_model_override("openrouter" if decision_provider == "auto" else decision_provider,
                                          decision_model_id)
        if problem:
            raise HTTPException(status_code=422, detail=problem)

    logger.info('Evaluation request accepted; request_id=%s', getattr(request.state, 'request_id', None))

    # 1. Transform claim to 29-feature vector
    t_prep_start = time.perf_counter()
    feat_vec = transform_single_claim(claim_dict, preprocessor=prep)
    prep_ms = (time.perf_counter() - t_prep_start) * 1000.0

    # 2. Evaluate all 6 ML/DL models
    t_ml_start = time.perf_counter()
    ml_results = {}
    probs_list = []

    # Fixed demo threshold, not a claim of probability calibration.
    thresholds = {
        'LogisticRegression': 0.50,
        'RandomForest': 0.50,
        'XGBoost': 0.50,
        'SVM': 0.50,
        'GradientBoosting': 0.50,
        'DenseMLP': 0.50
    }

    for name, model in models.items():
        t0 = time.perf_counter()
        p = float(classifier_scores(model, feat_vec)[0])
        latency_ms = (time.perf_counter() - t0) * 1000.0

        th = thresholds.get(name, 0.50)
        pred = 1 if p >= th else 0
        probs_list.append(p)

        ml_results[name] = {
            'probability': round(p, 4),
            'prediction': pred,
            'verdict': 'Fraud' if pred == 1 else 'Legitimate',
            'threshold': th,
            'latency_ms': round(latency_ms, 3),
            'category': 'Deep Learning' if name == 'DenseMLP' else 'Classical ML',
            'model_version': f'{name}.joblib',
            'feature_count': int(feat_vec.shape[1]),
        }

    ml_ms = (time.perf_counter() - t_ml_start) * 1000.0
    consensus_risk = float(np.mean(probs_list))
    consensus_pred = 1 if consensus_risk >= 0.50 else 0

    logger.debug(
        f"[PIPELINE EVAL] 6-Model consensus probability: {consensus_risk*100:.1f}% "
        f"(XGBoost={ml_results.get('XGBoost', {}).get('probability')}, "
        f"DenseMLP={ml_results.get('DenseMLP', {}).get('probability')}) in {ml_ms:.2f}ms"
    )

    # 3. Explainable AI (XAI) feature attribution using best tree model
    t_xai_start = time.perf_counter()
    best_explainer_model = models.get('RandomForest') or models.get('XGBoost') or list(models.values())[0]
    xai_explanation = explain_single_claim(
        claim_vector=feat_vec,
        feature_names=feature_names,
        baseline_vector=baseline if baseline is not None else np.zeros_like(feat_vec),
        model=best_explainer_model,
        top_k=5
    )
    xai_ms = (time.perf_counter() - t_xai_start) * 1000.0

    # 4a. Evaluate Cluster-Free 28-Feature Realistic Intake Suite (ML + DL)
    t_intake_start = time.perf_counter()
    intake_suite = evaluate_intake_suite(claim_dict)
    intake_ms = (time.perf_counter() - t_intake_start) * 1000.0

    # 4b. Evaluate Approach 2 (Tabular Deep Learning Suite: PyTorch MLP, ResidualMLP, CNN1D, TabTransformer, Autoencoder)
    t_dl_start = time.perf_counter()
    dl_suite = evaluate_deep_learning_suite(claim_dict)
    dl_ms = (time.perf_counter() - t_dl_start) * 1000.0

    # 4c. Evaluate Approach 3 (7-Tool Multi-Agent Investigation + 4,500-Claim KNN Similarity)
    t_agentic_start = time.perf_counter()
    agentic_pipeline = run_agentic_investigation(
        claim_dict,
        ml_results=ml_results,
        dl_suite=dl_suite,
        intake_suite=intake_suite,
        xai_explanation=xai_explanation,
    )
    agentic_ms = (time.perf_counter() - t_agentic_start) * 1000.0
    signals = decision_signals(intake_suite, dl_suite, agentic_pipeline)
    wants_summary = options['agent_reasoning'] == 'gemini'
    overlapping = wants_summary and decision_provider != 'heuristic'
    synthesis_stages = []
    if overlapping:
        cloud_start = time.perf_counter()
        summary = request.app.state.agent_summaries.submit(
            copy_context().run, agent_synthesis_stages, agentic_pipeline, resources['decision_model'])
    elif wants_summary:
        synthesis_stages = agent_synthesis_stages(agentic_pipeline, resources['decision_model'])

    # The full decision receives upstream measured signals. The local policy
    # keeps its benchmarked thresholds so the offline results stay comparable.
    t_decision_start = time.perf_counter()
    decision_engine = (ClaimDecisionModel(api_key=custom_key) if custom_key
                       else resources.get('decision_model') or ClaimDecisionModel())
    decision = decision_engine.evaluate_claim(
        claim_dict, ml_results, xai_explanation,
        preferred_provider=decision_provider, model_override=decision_model_id,
        decision_focus=options['decision_focus'],
        allow_backup=options['decision_allow_backup'],
        extra_evidence=signals,
    )
    decision_ms = (time.perf_counter() - t_decision_start) * 1000.0
    t_handoff_start = time.perf_counter()
    handoff = build_review_handoff(decision, agentic_pipeline)
    handoff_ms = (time.perf_counter() - t_handoff_start) * 1000.0
    if overlapping:
        synthesis_stages = summary.result()
        synthesis_stages.append({
            "stage": "Combined cloud review", "status": "PASS",
            "latency_ms": round((time.perf_counter() - cloud_start) * 1000.0, 3),
            "detail": "Elapsed time for Agent K narration and Decision evidence scheduled together",
        })

    # 4d. Cross-Paradigm Consensus Synthesis
    if feature_track == "intake" and intake_suite.get("ready"):
        ml_risk_pct = float(intake_suite.get("intake_tree_consensus_pct", round(consensus_risk * 100.0, 1)))
        intake_dl = intake_suite.get("intake_dl_mean_pct")
        dl_risk_pct = float(intake_dl) if intake_dl is not None else dl_suite.get("mean_dl_risk_pct")
        consensus_risk = round(ml_risk_pct / 100.0, 4)
        consensus_pred = 1 if consensus_risk >= 0.50 else 0
    else:
        ml_risk_pct = round(consensus_risk * 100.0, 1)
        dl_risk_pct = dl_suite.get("mean_dl_risk_pct")

    agentic_risk_pct = agentic_pipeline.get("agentic_risk_pct")
    decision_verdict = decision.get("verdict", "FLAGGED_FOR_INVESTIGATION")

    # Four-paradigm vote. An unavailable paradigm (e.g. DL checkpoints failed to
    # load) is left out instead of being counted as a 50 % "fraud" vote.
    votes = {"classical_ml": ml_risk_pct >= 50.0}
    if dl_risk_pct is not None:
        votes["deep_learning"] = float(dl_risk_pct) >= 50.0
    if agentic_risk_pct is not None:
        votes["agentic_ai"] = float(agentic_risk_pct) >= 50.0
    votes["decision_model"] = decision_verdict in ["ESCALATED_TO_SIU", "REJECTED", "DENIED", "FLAGGED_FOR_INVESTIGATION"]
    voting = len(votes)
    fraud_votes = sum(votes.values())
    agreement_pct = round((fraud_votes / voting if 2 * fraud_votes >= voting else (voting - fraud_votes) / voting) * 100.0, 1)
    if 2 * fraud_votes == voting:
        concordant_class = "Split · manual review"
    else:
        concordant_class = "Fraud" if 2 * fraud_votes > voting else "Legitimate"

    four_paradigms = {
        "paradigm_1_classical_ml": {
            "name": (
                "Approach 1: 28-Feat Cluster-Free Intake"
                if feature_track == "intake"
                else "Approach 1: Tree & Linear Ensembles"
            ),
            "risk_pct": ml_risk_pct,
            "verdict": "Fraud" if ml_risk_pct >= 50 else "Legitimate",
            "score_note": "Uncalibrated model-score mean; correlated models are not independent votes",
            "models_count": len(ml_results)
        },
        "paradigm_2_deep_learning": {
            "name": "Approach 2: Tabular Deep Learning Suite (PyTorch)",
            "risk_pct": dl_risk_pct,
            "verdict": dl_suite.get("dl_consensus_verdict", "Legitimate"),
            "score_note": "Supervised score mean; Autoencoder is excluded",
            "models_count": len(dl_suite.get("models", {}))
        },
        "paradigm_3_agentic_ai": {
            "name": "Approach 3: 7-Tool Agentic Investigation Graph",
            "risk_pct": agentic_risk_pct,
            "verdict": agentic_pipeline.get("agentic_verdict", "Legitimate"),
            "agents_count": len(agentic_pipeline.get("agent_tools", [])),
            "deliberation_status": agentic_pipeline.get("deliberation_status", "CONCLUDED")
        },
        "paradigm_4_decision_intelligence": {
            "name": "Approach 4: Structured Decision Support",
            "engine": decision.get("engine", "Clinical Heuristic"),
            "verdict": decision_verdict,
            "confidence_score": decision.get("confidence_score"),
            "confidence_kind": decision.get("confidence_kind"),
            "decision_source": decision.get("decision_source"),
        },
        "inter_paradigm_agreement_pct": agreement_pct,
        "concordant_consensus": concordant_class,
        "votes": votes,
        "voting_paradigms": voting,
    }

    # 5. Persist to SQLite Database
    t_db_start = time.perf_counter()
    claim_id = save_claim(claim_dict, user_id=user_id, is_mock=0, agentic_audit=agentic_pipeline)
    for m_name, m_res in ml_results.items():
        save_evaluation(
            claim_id=claim_id,
            model_name=m_name,
            probability=m_res['probability'],
            predicted_class=m_res['prediction'],
            threshold=m_res['threshold'],
            latency_ms=m_res['latency_ms']
        )
    for m_name, m_res in dl_suite.get("models", {}).items():
        save_evaluation(claim_id, f"DL:{m_name}", m_res["probability"],
                        int(m_res["prediction"] == "Fraud"), 0.5, m_res["latency_ms"])
    db_ms = (time.perf_counter() - t_db_start) * 1000.0

    total_latency_ms = (time.perf_counter() - t_start) * 1000.0
    agent_tools = agentic_pipeline.get("agent_tools", [])
    degraded_tools = [t["tool"] for t in agent_tools if t.get("status") != "SUCCESS"]
    fallback_note = decision.get("provider_fallback_reason")
    stages = [
        {"stage": "Validation & preprocessing", "status": "PASS", "latency_ms": round(prep_ms, 3), "detail": f"{feat_vec.shape[1]} features; ClaimStatus and target excluded"},
        {"stage": "Approach 1 · ML + DenseMLP", "status": "PASS", "latency_ms": round(ml_ms, 3), "detail": f"{len(ml_results)} checkpoint inferences; mean {consensus_risk * 100:.1f}%"},
        {"stage": "XAI sensitivity", "status": "PASS", "latency_ms": round(xai_ms, 3), "detail": xai_explanation["method"]},
        {"stage": "Cluster-free intake comparison", "status": "PASS" if intake_suite.get("ready") else "UNAVAILABLE", "latency_ms": round(intake_ms, 3), "detail": "28-feature comparison"},
        {"stage": "Approach 2 · PyTorch DL", "status": dl_suite_status(dl_suite), "latency_ms": round(dl_ms, 3),
         "detail": (f"{len(dl_suite.get('models', {}))}/5 networks; supervised mean "
                    + (f"{dl_risk_pct}%" if dl_risk_pct is not None else "unavailable")
                    + "; Autoencoder is an anomaly indicator"
                    if dl_suite.get("models") else dl_suite.get("error", "DL suite unavailable"))},
        {"stage": "Approach 3 · Agent K", "status": "PASS" if not degraded_tools else "DEGRADED", "latency_ms": round(agentic_ms, 3),
         "detail": f"{len(agent_tools)} tools; {agentic_pipeline.get('agentic_verdict')} at {agentic_risk_pct}%"
                   + (f"; degraded: {', '.join(degraded_tools)}" if degraded_tools else "")},
        *synthesis_stages,
        {"stage": "Decision support", "status": decision_stage_status(decision), "latency_ms": round(decision_ms, 3),
         "detail": f"{decision.get('engine', 'unknown')} -> {decision.get('verdict')}"
                   + (f" · {fallback_note}" if fallback_note and decision.get('requested_provider') != 'heuristic' else "")},
        {"stage": "Review handoff", "status": "PASS", "latency_ms": round(handoff_ms, 3),
         "detail": f"{handoff['route']} · {handoff['reason']}"},
        {"stage": "SQLite audit persistence", "status": "PASS", "latency_ms": round(db_ms, 3), "detail": f"Claim {claim_id}; {len(ml_results) + len(dl_suite.get('models', {}))} model records"},
    ]
    run_log = {
        "run_type": "full_evaluation",
        "request_id": getattr(request.state, "request_id", None),
        "stages": stages,
        "total_latency_ms": round(total_latency_ms, 2),
        "decision_source": decision.get("decision_source"),
        "review_handoff": handoff,
        "provider_attempts": decision.get("provider_attempts", []),
        "agent_tools": [{k: t.get(k) for k in ("tool", "status", "latency_ms", "started_at")} for t in agent_tools],
        "votes": votes,
    }
    save_adjudication_audit(claim_id, decision, xai_explanation, run_log=run_log)

    logger.info(
        f"[POST /api/evaluate COMPLETE] Claim ID={claim_id} | Verdict={decision.get('verdict')} | "
        f"Consensus={consensus_risk*100:.1f}% | Track={feature_track} | Provider={decision_provider} | "
        f"Latency: Total={total_latency_ms:.1f}ms"
    )

    return {
        "success": True,
        "request_id": getattr(getattr(request, "state", None), "request_id", uuid4().hex[:12]),
        "requires_human_review": True,
        "telemetry": {"run_type": "full_evaluation", "stages": stages, "total_latency_ms": round(total_latency_ms, 2),
                      "decision_source": decision.get("decision_source", decision.get("engine")),
                      "provider_attempts": decision.get("provider_attempts", [])},
        "claim_id": claim_id,
        "claim_reference": f"CLM-AUDIT-{claim_id:04d}",
        "feature_track": feature_track,
        "consensus_risk": round(consensus_risk, 4),
        "consensus_verdict": "Fraud" if consensus_pred == 1 else "Legitimate",
        "ml_evaluations": ml_results,
        "intake_evaluations": intake_suite,
        "dl_evaluations": dl_suite,
        "agentic_evaluation": agentic_pipeline,
        "four_paradigms": four_paradigms,
        "xai_explanation": xai_explanation,
        "decision_audit": decision,
        "review_handoff": handoff,
        "total_latency_ms": round(total_latency_ms, 2)
    }


if __name__ == "__main__":
    import uvicorn
    print(f"Starting Dedicated Approach 1 Web Application on http://{WEBAPP_HOST}:{WEBAPP_PORT} ...")
    # Import as "webapp.app" so ml-service's "app" package is not shadowed and
    # the chat router reuses this module's model cache.
    uvicorn.run("webapp.app:app", host=WEBAPP_HOST, port=WEBAPP_PORT, reload=False, app_dir=str(APPROACH_ROOT))
