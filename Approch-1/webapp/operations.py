"""Fraud-operations API: claim intelligence, documents, cases, knowledge, rules, governance, research.

Mounted by ``webapp/app.py``. Model-running and case routes require sign-in;
evidence and knowledge routes are public, like the other evidence endpoints.
"""
from __future__ import annotations

import csv
import io
import json
import time
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Literal, Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from starlette.concurrency import run_in_threadpool

from src import case_management as cases
from src.auth_and_chat import require_user
from src.claim_intelligence import assess_claim, serving_config
from src.config import RAW_DATA_PATH
from src.database import get_claim_details
from src.document_forensics import MAX_BYTES, analyze_document
from src.governance import drift_report, model_inventory
from src.logger import get_webapp_logger
from src.policy_rag import corpus_summary, get_index
from src.rules_engine import backtest, load_ruleset

logger = get_webapp_logger("approach1.operations")
router = APIRouter(tags=["fraud operations"])
ROOT = Path(__file__).resolve().parents[2]
AUDIT_JSON = ROOT / "submission" / "results" / "research_audit.json"
RESEARCH_FIGURES = ROOT / "submission" / "figures" / "research"
DOCUMENT_FACT_KEYS = ("doc_amount_difference_ratio", "doc_duplicate", "doc_line_items_mismatch", "doc_tamper_signal_count")


class IntakeClaim(BaseModel):
    """The ten intake fields used by the cluster-free model (Cluster is accepted and ignored)."""
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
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
    Cluster: Optional[int] = Field(default=None, ge=0, le=3, description="Ignored: not part of the intake contract")

    @field_validator("ClaimDate")
    @classmethod
    def iso_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("ClaimDate must be YYYY-MM-DD") from exc
        if not 1900 <= parsed.year <= 2100:
            raise ValueError("ClaimDate must be between 1900 and 2100")
        return parsed.isoformat()

    def intake(self) -> Dict[str, Any]:
        return self.model_dump(exclude={"Cluster"})


class DocumentFacts(BaseModel):
    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)
    doc_amount_difference_ratio: Optional[float] = Field(default=None, ge=0, le=1e6)
    doc_duplicate: Optional[bool] = None
    doc_line_items_mismatch: Optional[bool] = None
    doc_tamper_signal_count: Optional[int] = Field(default=None, ge=0, le=20)


class AssessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    claim: IntakeClaim
    document_facts: Optional[DocumentFacts] = None
    explanation_mode: Literal["local", "gemini"] = "local"


class CaseRequest(AssessRequest):
    claim_id: Optional[int] = Field(default=None, ge=1)
    assignee: Optional[str] = Field(default=None, min_length=3, max_length=60)
    note: Optional[str] = Field(default=None, max_length=2000)


class NoteRequest(BaseModel):
    note: str = Field(min_length=1, max_length=2000)


class TransitionRequest(BaseModel):
    to_status: Literal[cases.STATUSES]  # type: ignore[valid-type]
    reason: str = Field(min_length=3, max_length=1000)
    evidence: Optional[str] = Field(default=None, max_length=1000)


class AssignRequest(BaseModel):
    username: str = Field(min_length=3, max_length=60)


def _facts(payload: Optional[DocumentFacts]) -> Optional[Dict[str, Any]]:
    if payload is None:
        return None
    facts = {k: v for k, v in payload.model_dump().items() if v is not None}
    return facts or None


def _case_error(exc: cases.CaseError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=str(exc))


# --------------------------------------------------------------------------- claim intelligence
@router.post("/api/intel/assess")
def intel_assess(payload: AssessRequest, request: Request):
    """Explainable, risk-controlled assessment; nothing is saved."""
    require_user(request)
    try:
        result = assess_claim(payload.claim.intake(), _facts(payload.document_facts), payload.explanation_mode)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"success": True, "request_id": getattr(request.state, "request_id", None),
            "claim": payload.claim.intake(), **result}


@router.get("/api/intel/config")
def intel_config():
    config = serving_config()
    return {k: config[k] for k in ("source", "investigation_cost", "calibration_served", "f1_threshold")} | {
        "conformal_alpha": (config.get("conformal") or {}).get("alpha"), "model_limit": config.get("shortcut")}


@router.post("/api/documents/analyze")
async def documents_analyze(request: Request, file: UploadFile = File(...), claim_json: Optional[str] = Form(default=None),
                            allow_cloud_vlm: bool = Form(default=False), claim_reference: Optional[str] = Form(default=None)):
    """Forensic analysis of one bill. Only the SHA-256 and dHash are stored."""
    user = require_user(request)
    content = await file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Document must be at most 10 MB")
    claim = None
    if claim_json:
        try:
            claim = IntakeClaim.model_validate(json.loads(claim_json)).intake()
        except (ValueError, ValidationError) as exc:
            raise HTTPException(status_code=422, detail="claim_json must contain the intake fields") from exc
    started = time.perf_counter()
    try:
        report = await run_in_threadpool(analyze_document, content, claim, user_id=user["id"],
                                         allow_cloud_vlm=False,
                                         claim_reference=(claim_reference or "")[:60] or None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    elapsed = round((time.perf_counter() - started) * 1000, 2)
    stages = [
        {"stage": "Type check and fingerprint", "status": "PASS", "latency_ms": None,
         "detail": f"{report['kind'].upper()} · {report['pages']} page(s) · SHA-256 {report['sha256'][:12]}…"},
        {"stage": "Text and field extraction", "status": "PASS" if report["extracted"] else "UNAVAILABLE", "latency_ms": None,
         "detail": f"{len(report['extracted'])} field(s); text layer {'yes' if report['text_layer'] else 'no'}"},
        {"stage": "Vision-language reading", "status": {"ok": "PASS", None: "SKIPPED"}.get((report.get("vlm") or {}).get("status"), "FALLBACK"),
         "latency_ms": None, "detail": (report.get("vlm") or {}).get("reason", "not needed: text layer present")},
        {"stage": "Consistency and forensics", "status": "PASS" if report["verdict"] == "CONSISTENT" else "DEGRADED",
         "latency_ms": elapsed, "detail": f"{report['verdict']} · integrity {report['integrity_score']} · "
                                          f"{len(report['signals'])} signal(s)"},
    ]
    return {"success": True, "filename": (file.filename or "")[:120], **report,
            "telemetry": {"run_type": "document_forensics", "stages": stages, "total_latency_ms": elapsed}}


# --------------------------------------------------------------------------- cases
def _claim_access(claim_id: int, user_id: int) -> Dict[str, Any]:
    record = get_claim_details(claim_id)
    if not record:
        raise HTTPException(status_code=404, detail="Claim record not found")
    if int(record.get("is_mock_sample") or 0) == 0 and record.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="This claim belongs to another account.")
    return record


@router.get("/api/cases/metrics")
def case_metrics(request: Request):
    return cases.queue_metrics(require_user(request)["id"])


@router.get("/api/cases/export")
def case_export(request: Request):
    rows = cases.export_labels(require_user(request)["id"])
    buffer = io.StringIO()
    fields = ["case_reference", "disposition", "label", "route", "priority", "risk_probability", "ClaimAmount",
              "PatientIncome", "PatientAge", "ClaimType", "ProviderSpecialty", "ClaimSubmissionMethod", "ClaimDate"]
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="case_dispositions.csv"',
                             "Cache-Control": "private, no-store"})


@router.get("/api/cases")
def case_list(request: Request, status: Optional[str] = Query(default=None, max_length=40),
              limit: int = Query(default=100, ge=1, le=500)):
    return cases.list_cases(require_user(request)["id"], status, limit)


@router.post("/api/cases")
def case_open(payload: CaseRequest, request: Request):
    """Assess the claim on the server and open a case from that assessment."""
    user = require_user(request)
    claim = payload.claim.intake()
    reference = None
    if payload.claim_id:
        record = _claim_access(payload.claim_id, user["id"])
        reference = record.get("claim_reference")
    assessment = assess_claim(claim, _facts(payload.document_facts), "local")
    try:
        case = cases.open_case(user["id"], claim, assessment, payload.claim_id, reference, payload.assignee, payload.note)
    except cases.CaseError as exc:
        raise _case_error(exc) from exc
    return {"success": True, "case": case}


@router.get("/api/cases/{case_id}")
def case_detail(case_id: int, request: Request):
    try:
        return cases.get_case(case_id, require_user(request)["id"])
    except cases.CaseError as exc:
        raise _case_error(exc) from exc


@router.post("/api/cases/{case_id}/notes")
def case_note(case_id: int, payload: NoteRequest, request: Request):
    try:
        return cases.add_note(case_id, require_user(request)["id"], payload.note)
    except cases.CaseError as exc:
        raise _case_error(exc) from exc


@router.post("/api/cases/{case_id}/transition")
def case_transition(case_id: int, payload: TransitionRequest, request: Request):
    try:
        return cases.transition(case_id, require_user(request)["id"], payload.to_status, payload.reason, payload.evidence)
    except cases.CaseError as exc:
        raise _case_error(exc) from exc


@router.post("/api/cases/{case_id}/assign")
def case_assign(case_id: int, payload: AssignRequest, request: Request):
    try:
        return cases.assign(case_id, require_user(request)["id"], payload.username)
    except cases.CaseError as exc:
        raise _case_error(exc) from exc


# --------------------------------------------------------------------------- knowledge and rules
@router.get("/api/knowledge/corpus")
def knowledge_corpus():
    return corpus_summary()


@router.get("/api/knowledge/search")
def knowledge_search(q: str = Query(min_length=2, max_length=300), k: int = Query(default=5, ge=1, le=10)):
    started = time.perf_counter()
    hits = get_index().search(q, k=k)
    return {"query": q, "hits": hits, "latency_ms": round((time.perf_counter() - started) * 1000, 3),
            "method": corpus_summary()["retrieval"]}


@router.get("/api/knowledge/chunk/{chunk_id}")
def knowledge_chunk(chunk_id: str):
    chunk = get_index().get(chunk_id[:20])
    if not chunk:
        raise HTTPException(status_code=404, detail="Unknown clause id")
    return chunk


@router.get("/api/rules")
def rules_catalog():
    return load_ruleset()


@lru_cache(maxsize=1)
def _rule_backtest() -> Dict[str, Any]:
    from sklearn.model_selection import train_test_split
    frame = pd.read_excel(RAW_DATA_PATH)
    y = (frame["ClaimLegitimacy"] == "Fraud").astype(int).to_numpy()
    columns = ["PatientAge", "PatientGender", "PatientIncome", "PatientMaritalStatus", "PatientEmploymentStatus",
               "ProviderSpecialty", "ClaimType", "ClaimSubmissionMethod", "ClaimAmount", "ClaimDate"]
    data = frame[columns].copy()
    data["ClaimDate"] = pd.to_datetime(data["ClaimDate"]).dt.strftime("%Y-%m-%d")
    idx = np.arange(len(frame))
    train, rest = train_test_split(idx, test_size=0.30, random_state=42, stratify=y)
    _, test = train_test_split(rest, test_size=0.50, random_state=42, stratify=y[rest])
    return {"note": "Thresholds were chosen by the project team after seeing the workbook, so the full-workbook figures "
                    "are descriptive. The test split is the seed-42 holdout used across the project.",
            "test_split": backtest(data.iloc[test], y[test]), "full_workbook": backtest(data, y)}


@router.get("/api/rules/backtest")
def rules_backtest():
    return _rule_backtest()


# --------------------------------------------------------------------------- governance and research evidence
@router.get("/api/governance/registry")
def governance_registry():
    return model_inventory()


@router.get("/api/governance/drift")
def governance_drift(request: Request, cohort: Literal["submitted", "benchmark"] = "submitted"):
    require_user(request)
    return drift_report(cohort)


@router.get("/api/research/audit")
def research_audit():
    if not AUDIT_JSON.is_file():
        raise HTTPException(status_code=404, detail="Run python submission/scripts/research_audit.py first")
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    data["figure_urls"] = [f"/api/research/figures/{Path(path).name}" for path in data.get("figures", [])]
    return JSONResponse(data, headers={"Cache-Control": "no-cache"})


@router.get("/api/research/figures/{name}")
def research_figure(name: str):
    safe = Path(name).name
    path = RESEARCH_FIGURES / safe
    if safe != name or not safe.endswith(".png") or not path.is_file():
        raise HTTPException(status_code=404, detail="Figure not found")
    return FileResponse(path, media_type="image/png")
