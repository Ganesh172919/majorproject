"""
User Authentication, Saved Answer Retrieval & Multi-Approach Model Chat Router.
================================================================================
Provides FastAPI routes for:
  - User account creation, login, logout, and current-session verification
  - Per-user saved evaluation + chat history retrieval ("get all answers")
  - Auxiliary India-themed synthetic benchmark cases & telemetry
  - Conversational "Talk with All Models" interface across Approaches 1, 2, 3, and 4
"""

from __future__ import annotations

import json
import re
import time
import ipaddress
import hashlib
from typing import Any, Dict, List, Optional, Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, StrictBool
from .privacy import PRIVACY_NOTICE_VERSION, consent_status, security_event
from .provider_runtime import REQUEST_USER_ID

from .config import EVALUATION_DIR, SESSION_TTL_HOURS, ENABLE_DEMO_LOGIN, DEMO_LOGIN_USERNAME
from .database import (
    DEMO_ACCOUNT_NAMES,
    authenticate_user,
    create_user_account,
    get_claim_details,
    get_claims_by_user,
    get_connection,
    get_indian_agentic_claims,
    get_user_by_token,
    get_user_id_by_username,
    invalidate_session,
    start_user_session,
    hash_session_token,
)
from .runtime_state import reserve_login, finish_login, sign_out_other_sessions
from .logger import get_logger

logger = get_logger("approach1.auth_and_chat")

router = APIRouter()

SESSION_COOKIE_NAME = "hf_session"
SESSION_MAX_AGE_SECONDS = int(SESSION_TTL_HOURS * 3600)
LOOPBACK_HOSTS = {"127.0.0.1", "::1", "localhost", "testclient", "::ffff:127.0.0.1"}

# Shared brute-force guard: 5 failed sign-ins for the same
# (client address, identifier) within 10 minutes returns HTTP 429.
LOGIN_FAILURE_LIMIT = 5
LOGIN_FAILURE_WINDOW_SECONDS = 600

def client_address(request: Request) -> str:
    peer = request.client.host if request.client else 'unknown'
    if peer in {'127.0.0.1', '::ffff:127.0.0.1'}:
        forwarded = request.headers.get('x-forwarded-for', '').split(',')[0].strip()
        if forwarded:
            try:
                return str(ipaddress.ip_address(forwarded))
            except ValueError:
                pass
    return peer


def _login_key(request: Request, identifier: str) -> str:
    host = client_address(request)
    return f"{host}|{identifier.strip().lower()}"


def _set_session_cookie(response: Response, request: Request, token: str) -> None:
    agent_hash = hashlib.sha256(request.headers.get('user-agent', '').encode()).hexdigest()
    conn = get_connection()
    try:
        with conn:
            conn.execute('UPDATE user_sessions SET user_agent_hash=? WHERE token_hash=?', (agent_hash,hash_session_token(token)))
    finally:
        conn.close()
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=request.url.scheme == "https" or (request.client is not None and request.client.host in LOOPBACK_HOSTS
                                                   and request.headers.get('x-forwarded-proto') == 'https'),
        samesite="lax",
        max_age=SESSION_MAX_AGE_SECONDS,
    )


def _public_user(user: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """A session token belongs only in the HttpOnly cookie, never in JSON."""
    if user is None:
        return None
    return {key: user[key] for key in ("id", "username", "full_name", "role", "email", "last_login") if key in user}


def _ensure_chat_table() -> None:
    """Create persistent chat answer table inside claims_decision.db if absent."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            target_scope TEXT NOT NULL,
            user_message TEXT NOT NULL,
            claim_id INTEGER,
            responses_json TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
    conn.execute('CREATE INDEX IF NOT EXISTS idx_chat_user_page ON user_chat_logs(user_id,id DESC)')
    conn.commit()
    conn.close()


_ensure_chat_table()


def resolve_session_token(request: Request) -> Optional[str]:
    """Extract session token from Bearer header or session cookie."""
    auth_hdr = request.headers.get("authorization") or ""
    if auth_hdr.lower().startswith("bearer "):
        return auth_hdr[7:].strip()
    cookie_tok = request.cookies.get(SESSION_COOKIE_NAME)
    return cookie_tok.strip() if cookie_tok else None


def resolve_current_user(request: Request) -> Optional[Dict[str, Any]]:
    """Return currently signed-in user dict or None."""
    tok = resolve_session_token(request)
    user = get_user_by_token(tok) if tok else None
    if user and user["username"] in DEMO_ACCOUNT_NAMES and not demo_login_available(request):
        return None
    if user:
        request.state.auth_user_id = user["id"]
        REQUEST_USER_ID.set(user['id'])
    return user


def require_user(request: Optional[Request]) -> Dict[str, Any]:
    """Guard for model-running routes: every evaluation belongs to an account.

    Raises HTTP 401 with a message the website shows next to the sign-in button.
    """
    user = resolve_current_user(request) if request is not None else None
    if not user:
        raise HTTPException(status_code=401, detail="Sign in to run the models. Saved portal evaluations belong to your account.")
    return user


def demo_login_available(request: Request) -> bool:
    if not ENABLE_DEMO_LOGIN:
        return False
    host = client_address(request)
    return (
        host in LOOPBACK_HOSTS
        or host.startswith("127.")
        or host.endswith("127.0.0.1")
        or host in ("::1", "localhost")
    )


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field("Healthcare Fraud Analyst", max_length=80)
    sign_in: bool = True
    consent_account: StrictBool
    consent_cloud: StrictBool = False
    adult_confirmed: StrictBool
    notice_version: str = Field(min_length=1, max_length=100)


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=2, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class ChatDecisionOptions(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    provider: Literal['heuristic', 'openrouter'] = 'heuristic'
    model: Optional[Literal['respan/span-01-lite:free', 'parallel/decisions-fast:free']] = None
    focus: Literal['screening', 'disagreement', 'missing_evidence'] = 'screening'
    allow_backup: bool = False


class ModelChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)
    message: str = Field(..., min_length=1, max_length=2000)
    target: Literal["all", "everything", "approach1", "approach2", "approach3", "approach4"] = "all"
    claim_id: Optional[int] = Field(default=None, ge=1)
    claim_data: Optional[Dict[str, Any]] = None
    decision_options: Optional[ChatDecisionOptions] = None


@router.post("/api/auth/register")
def api_register(payload: RegisterRequest, response: Response, request: Request):
    """Register a new account, optionally starting a session for older clients."""
    if not payload.consent_account or not payload.adult_confirmed:
        raise HTTPException(status_code=422, detail='Account/history consent and adult confirmation are required')
    if payload.notice_version != PRIVACY_NOTICE_VERSION:
        raise HTTPException(status_code=409, detail='The privacy notice changed. Reload it before registering.')
    try:
        user = create_user_account(
            username=payload.username,
            full_name=payload.full_name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
            sign_in=payload.sign_in,
            consent_choices={'account_history': True, 'cloud_summary': payload.consent_cloud,
                             'adult_declaration': True, 'notice_version': payload.notice_version},
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if payload.sign_in:
        _set_session_cookie(response, request, user["session_token"])
    logger.info("Account registered")
    security_event('registration', user['id'])
    return {"success": True, "user": _public_user(user)}


@router.post("/api/auth/login")
def api_login(payload: LoginRequest, response: Response, request: Request):
    """Sign in with username/email and password."""
    key = _login_key(request, payload.identifier)
    attempt, retry_after = reserve_login(key, LOGIN_FAILURE_LIMIT, LOGIN_FAILURE_WINDOW_SECONDS)
    if retry_after:
        raise HTTPException(status_code=429, detail=f"Too many failed sign-in attempts. Retry in {retry_after} s.",
                            headers={"Retry-After": str(retry_after)})
    try:
        user = authenticate_user(payload.identifier, payload.password, allow_demo=demo_login_available(request))
    except Exception:
        finish_login(attempt, True)
        raise
    finish_login(attempt, bool(user))
    security_event('login_success' if user else 'login_failed', user['id'] if user else None)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username/email or password.")
    _set_session_cookie(response, request, user["session_token"])
    return {"success": True, "user": _public_user(user)}


@router.post("/api/auth/demo")
def api_demo_login(response: Response, request: Request):
    """One-click sign-in as the seeded QA reviewer, for localhost demonstrations only.

    Disabled with ``ENABLE_DEMO_LOGIN=false`` and refused for non-loopback clients,
    so it cannot be used once the portal is exposed on a network.
    """
    if not demo_login_available(request):
        raise HTTPException(status_code=403, detail="Demo sign-in is disabled on this server.")
    user_id = get_user_id_by_username(DEMO_LOGIN_USERNAME)
    user = start_user_session(user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=404, detail="Demo reviewer account is missing; restart the portal to seed it.")
    _set_session_cookie(response, request, user["session_token"])
    return {"success": True, "user": _public_user(user), "demo": True}


@router.post("/api/auth/logout")
def api_logout(request: Request, response: Response):
    """Sign out active session and clear cookie."""
    tok = resolve_session_token(request)
    if tok:
        invalidate_session(tok)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return {"success": True}


@router.get("/api/auth/me")
def api_me(request: Request, response: Response):
    """Return active authenticated profile."""
    user = resolve_current_user(request)
    response.headers["Cache-Control"] = "no-store"
    return {"authenticated": user is not None, "user": _public_user(user),
            "consents": consent_status(user['id']) if user else None,
            "demo_login_available": demo_login_available(request),
            "session_ttl_hours": SESSION_TTL_HOURS}


@router.post('/api/auth/logout-others')
def api_logout_other_sessions(request: Request):
    user = require_user(request)
    sign_out_other_sessions(user['id'], hash_session_token(resolve_session_token(request)))
    return {'success': True}


@router.get("/api/claims/my-history")
def api_my_history(request: Request, limit: int = Query(default=50, ge=1, le=200),
                   before_id: Optional[int] = Query(default=None, ge=1),
                   before_chat_id: Optional[int] = Query(default=None, ge=1)):
    """Retrieve all claim evaluations and saved chat answers for the signed-in user."""
    user = resolve_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Sign in required to retrieve saved user evaluations.")
    claims = get_claims_by_user(user["id"], limit=limit, before_id=before_id)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, target_scope, user_message, claim_id, responses_json, created_at "
        "FROM user_chat_logs WHERE user_id = ? AND id < ? ORDER BY id DESC LIMIT ?",
        (user["id"], before_chat_id or 9223372036854775807, limit),
    )
    chats = []
    for r in cursor.fetchall():
        entry = dict(r)
        try:
            entry["responses"] = json.loads(entry.pop("responses_json"))
        except Exception:
            entry["responses"] = {}
        chats.append(entry)
    conn.close()

    return {"user": _public_user(user), "claims_count": len(claims), "claims": claims, "chat_answers": chats,
            'next_before_id': claims[-1]['id'] if len(claims) == limit else None,
            'next_before_chat_id': chats[-1]['id'] if len(chats) == limit else None}


@router.get("/api/benchmark/indian")
def api_indian_benchmark():
    """Return the auxiliary India-themed synthetic cohort, not clinical field data."""
    claims = get_indian_agentic_claims()
    summary_file = EVALUATION_DIR / "indian_agentic_benchmark.json"
    summary: Dict[str, Any] = {}
    if summary_file.exists():
        try:
            summary = json.loads(summary_file.read_text(encoding="utf-8"))
        except Exception:
            summary = {}
    return {"count": len(claims), "summary": summary, "claims": claims}


def _extract_inline_claim(message: str) -> Optional[Dict[str, Any]]:
    """Parse optional claim amount/income/age overrides mentioned directly in user prompt."""
    amt_m = re.search(r"(?:amount|bill(?:ed)?)\s*(?:of|is|=|:)?\s*\$?([-+]?[\d,]+(?:\.\d+)?)", message, re.I)
    inc_m = re.search(r"income\s*(?:of|is|=|:)?\s*\$?([-+]?[\d,]+(?:\.\d+)?)", message, re.I)
    age_m = re.search(r"age\s*(?:is|=|:)?\s*(\d{1,3})", message, re.I)
    if not (amt_m or inc_m or age_m):
        return None
    out: Dict[str, Any] = {
        "PatientAge": int(age_m.group(1)) if age_m else 45,
        "PatientGender": "F",
        "PatientIncome": float(inc_m.group(1).replace(",", "")) if inc_m else 38000.0,
        "PatientMaritalStatus": "Married",
        "PatientEmploymentStatus": "Employed",
        "ProviderSpecialty": "Cardiology" if "cardio" in message.lower() else ("Orthopedics" if "ortho" in message.lower() else "General Practice"),
        "ClaimType": "Emergency" if "emerg" in message.lower() else ("Inpatient" if "inpat" in message.lower() else "Outpatient"),
        "ClaimSubmissionMethod": "Online",
        "ClaimAmount": float(amt_m.group(1).replace(",", "")) if amt_m else 4500.0,
        "ClaimDate": "2026-04-15",
        "Cluster": 1 if ("cluster 1" in message.lower() or "cluster=1" in message.lower()) else 0,
    }
    return out


@router.post("/api/chat")
def api_talk_with_all_models(payload: ModelChatRequest, request: Request):
    """
    Conversational endpoint letting the user query any or all of Approaches 1, 2, 3, and 4
    grounded in live loaded ML/DL models, Agentic stages, Tier-2 LLM, and optional claim data.
    """
    from webapp.app import (
        ClaimInput,
        evaluate_deep_learning_suite,
        get_loaded_resources,
    )
    started = time.perf_counter()
    user = resolve_current_user(request)
    decision_model = None

    # Resolve optional claim context from claim_id, payload.claim_data, or text extraction
    claim_ctx: Optional[Dict[str, Any]] = None
    if payload.claim_id:
        details = get_claim_details(payload.claim_id)
        if details:
            if details.get("is_mock_sample", 0) == 0 and (not user or details.get("user_id") != user["id"]):
                raise HTTPException(status_code=403, detail="This saved claim belongs to another user.")
            claim_ctx = {
                "PatientAge": details.get("patient_age", 45),
                "PatientGender": details.get("patient_gender", "F"),
                "PatientIncome": details.get("patient_income", 50000.0),
                "PatientMaritalStatus": details.get("patient_marital_status", "Married"),
                "PatientEmploymentStatus": details.get("patient_employment_status", "Employed"),
                "ProviderSpecialty": details.get("provider_specialty", "General Practice"),
                "ClaimType": details.get("claim_type", "Outpatient"),
                "ClaimSubmissionMethod": details.get("claim_submission_method", "Online"),
                "ClaimAmount": details.get("claim_amount", 1500.0),
                "ClaimDate": details.get("claim_date", "2026-04-15"),
                "Cluster": details.get("cluster", 0),
            }
        else:
            raise HTTPException(status_code=404, detail="Saved claim not found.")
    if payload.claim_data is not None:
        claim_ctx = dict(payload.claim_data)
    if claim_ctx is None:
        claim_ctx = _extract_inline_claim(payload.message)

    # The chat is another intake route, so it must enforce the SAME contract as
    # the playground. Otherwise negative amounts, unknown categories and dates
    # rejected by /api/evaluate could still reach models through chat.
    decision_provider = "heuristic"
    if claim_ctx is not None:
        try:
            validated_claim = ClaimInput.model_validate(claim_ctx)
        except ValidationError as exc:
            errors = [{"field": ".".join(str(p) for p in error["loc"]), "message": error["msg"]}
                      for error in exc.errors(include_input=False, include_context=False)]
            raise HTTPException(status_code=422, detail={"message": "Invalid claim context", "errors": errors}) from exc
        decision_provider = validated_claim.decision_provider
        decision_model_id = getattr(validated_claim, "decision_model_id", None)
        claim_ctx = validated_claim.model_dump(exclude={"custom_openrouter_key", "user_id", "decision_model_id",
                                                        "decision_temperature", "reviewer_note", "decision_allow_backup"})
        # Running the trained models is an account action; the no-claim project
        # guide below stays public so visitors can still ask general questions.
        if not user:
            raise HTTPException(status_code=401, detail="Sign in to analyse a claim with the models.")
    else:
        decision_model_id = None
    if payload.decision_options and claim_ctx:
        decision_provider = payload.decision_options.provider
        decision_model_id = payload.decision_options.model

    ml_live: Dict[str, Any] = {}
    dl_live: Dict[str, Any] = {}
    intake_live: Dict[str, Any] = {}
    agentic_live: Dict[str, Any] = {}
    target = payload.target.lower()
    want_all = target in ("all", "everything")
    if claim_ctx:
        resources = get_loaded_resources()
        models = resources.get("models", {})
        preprocessor = resources.get("preprocessor")
        decision_model = resources.get("decision_model")
        if not models or preprocessor is None:
            raise HTTPException(status_code=503, detail="Trained model resources unavailable; no substitute scores generated.")
        from .preprocessor import transform_single_claim
        from .agentic_engine import evaluate_intake_suite, run_agentic_investigation

        X_proc = transform_single_claim(claim_ctx, preprocessor)
        for m_name, clf in models.items():
            if not hasattr(clf, "predict_proba"):
                raise HTTPException(status_code=503, detail=f"Model {m_name} has no probability interface; no score invented.")
            model_started = time.perf_counter()
            from .inference_integrity import classifier_scores
            p = float(classifier_scores(clf, X_proc)[0])
            ml_live[m_name] = {"probability": round(p, 4), "prediction": int(p >= 0.50),
                               "latency_ms": round((time.perf_counter() - model_started) * 1000, 3)}
        if want_all or target in {"approach2", "approach3"}:
            dl_live = evaluate_deep_learning_suite(claim_ctx)
        if want_all or target in {"approach1", "approach3"}:
            intake_live = evaluate_intake_suite(claim_ctx)
        if want_all or target == "approach3":
            from .xai import explain_single_claim
            import numpy as np
            explainer = models.get("RandomForest") or next(iter(models.values()))
            baseline = resources.get("baseline_vector")
            xai_live = explain_single_claim(
                claim_vector=X_proc, feature_names=resources.get("feature_names"),
                baseline_vector=baseline if baseline is not None else np.zeros_like(X_proc),
                model=explainer, top_k=5)
            agentic_live = run_agentic_investigation(claim_ctx, ml_live, dl_live, intake_live, xai_live)

    ind_summary = {}
    ind_file = EVALUATION_DIR / "indian_agentic_benchmark.json"
    if ind_file.exists():
        try:
            ind_summary = json.loads(ind_file.read_text(encoding="utf-8"))
        except Exception:
            ind_summary = {}

    responses: Dict[str, Any] = {}

    # Answers are assembled from THIS request's measured outputs. Static paper
    # numbers are deliberately not pasted into a claim-specific explanation.
    if want_all or target == "approach1":
        if ml_live:
            scores = ", ".join(f"{name}: {row['probability']*100:.1f}%" for name, row in ml_live.items())
            answer = (
                f"Measured baseline model scores for this claim: {scores}. "
                "These scores are associations learned from the study dataset, not proof of fraud. "
                "Compare the cluster-free intake results because Cluster is a synthetic artifact."
            )
        else:
            answer = _query_cloud_advisor(None, payload.message, ind_summary, {}, {})
        responses["approach1"] = {
            "title": "Approach 1: Classical ML and DenseMLP",
            "answer": answer, "scores": ml_live,
            "intake_scores": intake_live.get("ml_intake", {}) if intake_live.get("ready") else {},
            "evidence_source": "live_local_inference" if ml_live else "project_description",
        }

    if want_all or target == "approach2":
        dl_models = dl_live.get("models", {}) if isinstance(dl_live, dict) else {}
        lines = [f"{name}: {value['probability']*100:.1f}% ({value.get('prediction', 'unknown')})"
                 for name, value in dl_models.items()
                 if isinstance(value, dict) and "probability" in value]
        answer = (
            "Measured PyTorch outputs: " + ", ".join(lines) + ". "
            if lines else "Approach 2 runs MLP, ResidualMLP, CNN1D, TabTransformer, and Autoencoder. "
        )
        answer += (
            "The Autoencoder score is normalized reconstruction error, not a calibrated fraud probability. "
            "Anomalous input can be legitimate, and fraud can reconstruct well. "
            "Compare PR-AUC, recall, false alarms and latency on the same held-out split."
        )
        if dl_live.get("error"):
            answer += " Deep-learning inference is currently unavailable; no substitute prediction was generated."
        if not claim_ctx:
            answer = _query_cloud_advisor(None, payload.message, ind_summary, {}, {})
        responses["approach2"] = {
            "title": "Approach 2: Deep Learning", "answer": answer,
            "scores": dl_models, "evidence_source": "live_local_inference" if lines else "project_description",
        }

    if want_all or target == "approach3":
        if agentic_live:
            rules = [row.get("rule_id", "unknown")
                     for row in (agentic_live.get("policy_rules") or {}).get("triggered_rules", [])]
            answer = (
                f"Local investigation verdict: {agentic_live.get('agentic_verdict', 'unavailable')}; "
                f"fused study risk: {agentic_live.get('agentic_risk_pct', 'unavailable')}%. "
                f"Triggered study rules: {', '.join(rules) or 'none'}. "
                "The tool trace combines model outputs, study rules, similar records and explanations. "
                "This is a deterministic research orchestrator, not an independently validated autonomous investigator."
            )
        else:
            answer = _query_cloud_advisor(None, payload.message, ind_summary, {}, {})
        responses["approach3"] = {
            "title": "Approach 3: Agentic Investigation", "answer": answer, "audit": agentic_live,
            "evidence_source": "live_local_orchestration" if agentic_live else "project_description",
        }

    if want_all or target == "approach4":
        decision = None
        if decision_model and claim_ctx and ml_live:
            decision = decision_model.evaluate_claim(
                claim_ctx, ml_live, preferred_provider=decision_provider,
                force_heuristic=decision_provider == "heuristic",
                model_override=decision_model_id,
                decision_focus=payload.decision_options.focus if payload.decision_options else validated_claim.decision_focus,
                allow_backup=payload.decision_options.allow_backup if payload.decision_options else validated_claim.decision_allow_backup,
            )
            kind = decision.get("confidence_kind", "not_calibrated")
            label = "rule support (not calibrated)" if kind == "policy_support_not_calibrated" else "typed answer probability (not calibrated on claims)"
            answer = (
                f"Study triage recommendation: {decision.get('verdict')}. "
                f"{label}: {float(decision.get('confidence_score', 0))*100:.1f}%. "
                f"Actual source: {decision.get('decision_source', 'unknown')} via {decision.get('engine')}. "
                f"{decision.get('clinical_reasoning', '')} "
                f"Actions: {'; '.join(decision.get('recommended_actions', []))}"
            )
            if decision.get("provider_fallback_reason"):
                answer += f" Provider note: {decision['provider_fallback_reason']}."
        else:
            answer = _query_cloud_advisor(decision_model, payload.message, ind_summary, ml_live, agentic_live)
        responses["approach4"] = {
            "title": "Decision Model: Evidence and Human Review", "answer": answer,
            "decision_audit": decision,
            "evidence_source": decision.get("decision_source") if decision else "local_project_guide",
        }

    # Guest guide requests are ephemeral; save only signed-in history.
    chat_id = None
    if user:
        conn = get_connection()
        try:
            with conn:
                cursor = conn.execute('INSERT INTO user_chat_logs (user_id,target_scope,user_message,claim_id,responses_json) VALUES (?,?,?,?,?)',
                    (user['id'], target, payload.message, payload.claim_id, json.dumps(responses)))
                chat_id = cursor.lastrowid
        finally:
            conn.close()

    return {
        "success": True,
        "chat_id": chat_id,
        "saved_for_user": user["username"] if user else None,
        "claim_analyzed": claim_ctx is not None,
        'explanation_claim': {field: claim_ctx[field] for field in (
            'ClaimAmount', 'PatientIncome', 'PatientAge', 'PatientGender', 'PatientMaritalStatus',
            'PatientEmploymentStatus', 'ProviderSpecialty', 'ClaimType', 'ClaimSubmissionMethod', 'ClaimDate')
            if field in claim_ctx} if claim_ctx else None,
        "claim_context_source": "submitted_form" if payload.claim_data is not None else (
            "saved_claim" if payload.claim_id else ("inline_text_with_study_defaults" if claim_ctx else "none")),
        "latency_ms": round((time.perf_counter() - started) * 1000, 3),
        "responses": responses,
    }


def _query_cloud_advisor(
    decision_model: Any, question: str, ind_summary: Dict[str, Any],
    ml_live: Dict[str, Any], agentic_live: Dict[str, Any],
) -> str:
    """Give an honest offline project guide when there is no claim evidence.

    Free-form Q&A previously bypassed decision validation and contained an
    unsupported 68% reduction claim. It now uses a small documented guide, with
    no extra cloud calls or inferred clinical facts. The existing helper name
    remains for compatibility with callers.
    """
    lower = question.lower()
    if any(term in lower for term in ("claimstatus", "leakage", "target leak")):
        return (
            "[Local project guide] ClaimStatus is recorded after adjudication. It is excluded before fitting "
            "and transforming features because Approved, Denied and Pending can reveal downstream decisions "
            "that are unavailable at intake. ClaimID, PatientID and ProviderID are also removed to prevent "
            "identifier memorization. This control does not remove every dataset shortcut: Cluster is synthetic, "
            "so the separate cluster-free intake results and untouched external labels remain necessary."
        )
    if "scale_pos_weight" in lower:
        return (
            "[Local project guide] At 6% positive prevalence, the negative-to-positive ratio is 94/6 = 15.6667. "
            "XGBoost scale_pos_weight applies this factor to positive-class training gradients and Hessians. "
            "It changes the optimization objective; it does not create more fraud cases, calibrate probabilities "
            "or guarantee generalization. Thresholds and precision/recall require held-out evaluation."
        )
    if "7" in lower and any(term in lower for term in ("tool", "agent k")):
        return (
            "[Local project guide] Agent K combines seven local tools: intake checks, trained ML, deep learning, "
            "study policy rules, similar-claim retrieval, cross-model disagreement and explanation/counterfactual "
            "sensitivity. Attach a synthetic benchmark claim to inspect the measured trace. Tool completion and "
            "agreement do not establish clinical validity or independently verified fraud."
        )
    if any(term in lower for term in ("accuracy", "pr-auc", "imbalance", "precision", "recall")):
        return (
            "[Local project guide] With 6% fraud prevalence, predicting every claim legitimate already yields 94% accuracy. "
            "PR-AUC measures precision across recall levels and has a prevalence-dependent random baseline near 0.06. "
            "Report recall, false positives, F1 and calibration alongside it, using untouched held-out data."
        )
    if any(term in lower for term in ("autoencoder", "reconstruction", "anomaly")):
        return (
            "[Local project guide] The Autoencoder learns to reconstruct legitimate training inputs. "
            "Its anomaly score is reconstruction error scaled against a validation-fitted threshold. "
            "Reconstruction difficulty does not establish fraud; see the measured held-out benchmark for its limitations."
        )
    if any(term in lower for term in ("explain", "xai", "shap", "reason")):
        return (
            "[Local project guide] XAI describes how model scores change relative to a chosen reference. "
            "Feature-ablation contributions depend on that reference and are not causal effects or exact SHAP values. "
            "Include claim data to inspect measured scores and the investigation trace."
        )
    return (
        "[Local project guide] This student project compares trained classical ML, tabular deep learning, "
        "a deterministic agentic tool workflow, and optional LLM explanations with local-rule fallback. "
        "Include valid claim data to run live local inference. Policy verdicts are study recommendations "
        "for human review; they do not establish fraud, authorize payment, or demonstrate clinical compliance."
    )
