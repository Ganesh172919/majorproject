"""Review-case management: queue, workflow, audit timeline and feedback labels.

Modelled on the case managers of open-source fraud platforms such as Marble
(checkmarble/marble) and on the procedure in ``knowledge/policy/siu_referral_sop.md``:

* a case is opened from an assessed claim with its route, priority and SLA;
* status changes follow an explicit state machine (SOP-2.2);
* closing requires a disposition and a reason, and confirmed fraud requires
  documentary evidence (SOP-3.1);
* every action is an append-only event with actor and timestamp;
* dispositions become labels for monitoring rule and model precision (SOP-4.2).

Access: a case is visible to its creator and its assignee.
"""
from __future__ import annotations

import json
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .database import get_connection

STATUSES = ("OPEN", "IN_REVIEW", "PENDING_INFO", "ESCALATED_SIU",
            "CLOSED_LEGITIMATE", "CLOSED_CONFIRMED_FRAUD", "CLOSED_INSUFFICIENT_EVIDENCE")
CLOSED = {"CLOSED_LEGITIMATE", "CLOSED_CONFIRMED_FRAUD", "CLOSED_INSUFFICIENT_EVIDENCE"}
TRANSITIONS = {
    "OPEN": {"IN_REVIEW", "ESCALATED_SIU", "CLOSED_LEGITIMATE"},
    "IN_REVIEW": {"PENDING_INFO", "ESCALATED_SIU", *CLOSED},
    "PENDING_INFO": {"IN_REVIEW", "CLOSED_INSUFFICIENT_EVIDENCE"},
    "ESCALATED_SIU": {"IN_REVIEW", *CLOSED},
}
SLA_HOURS = {"P1": 24, "P2": 72, "P3": 120, "P4": 240}
PRIORITY_ORDER = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}


class CaseError(ValueError):
    """Invalid case operation (maps to HTTP 400/403/404/409)."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


@contextmanager
def _db():
    with closing(get_connection()) as conn, conn:
        yield conn


def ensure_tables() -> None:
    with _db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS review_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_reference TEXT UNIQUE NOT NULL,
            claim_id INTEGER,
            claim_reference TEXT,
            claim_snapshot_json TEXT NOT NULL,
            assessment_json TEXT,
            created_by INTEGER NOT NULL,
            assignee_id INTEGER,
            status TEXT NOT NULL,
            route TEXT NOT NULL,
            priority TEXT NOT NULL,
            risk_probability REAL,
            amount REAL,
            expected_loss REAL,
            reason_codes_json TEXT,
            sla_due_at TEXT NOT NULL,
            disposition TEXT,
            disposition_reason TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            closed_at TEXT
        )""")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS case_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id INTEGER NOT NULL,
            actor_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            from_status TEXT,
            to_status TEXT,
            note TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES review_cases (id)
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_cases_owner ON review_cases(created_by, assignee_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_case_events_case ON case_events(case_id)")


def _event(conn, case_id: int, actor: int, kind: str, note: Optional[str] = None,
           before: Optional[str] = None, after: Optional[str] = None) -> None:
    conn.execute("INSERT INTO case_events (case_id, actor_id, event_type, from_status, to_status, note, created_at) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)", (case_id, actor, kind, before, after, note, _now().isoformat()))


def _row(conn, case_id: int, user_id: int) -> Dict[str, Any]:
    row = conn.execute("SELECT * FROM review_cases WHERE id = ?", (case_id,)).fetchone()
    if not row:
        raise CaseError("Case not found", 404)
    case = dict(row)
    if user_id not in (case["created_by"], case["assignee_id"]):
        raise CaseError("This case belongs to another reviewer.", 403)
    return case


def _public(case: Dict[str, Any], names: Dict[int, str]) -> Dict[str, Any]:
    now = _now()
    due = datetime.fromisoformat(case["sla_due_at"])
    open_case = case["status"] not in CLOSED
    out = {key: case[key] for key in ("id", "case_reference", "claim_id", "claim_reference", "status", "route", "priority",
                                      "risk_probability", "amount", "expected_loss", "sla_due_at", "disposition",
                                      "disposition_reason", "created_at", "updated_at", "closed_at")}
    out.update(reason_codes=json.loads(case.get("reason_codes_json") or "[]"),
               claim=json.loads(case["claim_snapshot_json"]),
               created_by=names.get(case["created_by"], str(case["created_by"])),
               assignee=names.get(case["assignee_id"]) if case.get("assignee_id") else None,
               sla_breached=open_case and now > due,
               hours_to_due=round((due - now).total_seconds() / 3600, 1) if open_case else None)
    return out


def _names(conn) -> Dict[int, str]:
    return {r["id"]: r["username"] for r in conn.execute("SELECT id, username FROM users")}


def open_case(user_id: int, claim: Dict[str, Any], assessment: Dict[str, Any], claim_id: Optional[int] = None,
              claim_reference: Optional[str] = None, assignee: Optional[str] = None, note: Optional[str] = None) -> Dict[str, Any]:
    ensure_tables()
    route = assessment["route"]
    now = _now()
    with _db() as conn:
        assignee_id = user_id
        if assignee:
            match = conn.execute("SELECT id FROM users WHERE username = ?", (assignee.strip().lower(),)).fetchone()
            if not match:
                raise CaseError("Assignee username not found", 404)
            assignee_id = match["id"]
        if claim_id is not None:
            existing = conn.execute("SELECT id FROM review_cases WHERE claim_id = ? AND created_by = ? AND closed_at IS NULL",
                                    (claim_id, user_id)).fetchone()
            if existing:
                raise CaseError(f"An open case already exists for this claim (case #{existing['id']}).", 409)
        status = "ESCALATED_SIU" if route["route"] == "ESCALATE_TO_SIU" else "OPEN"
        summary = {k: assessment[k] for k in ("probability", "threshold", "expected_loss", "investigation_cost",
                                               "reason_codes", "conformal", "model") if k in assessment}
        summary["rules"] = [{k: r[k] for k in ("id", "severity", "detail", "policy_refs")} for r in assessment["rules"]["fired"]]
        summary["top_drivers"] = assessment["treeshap"]["fields"][:5]
        cursor = conn.execute(
            "INSERT INTO review_cases (case_reference, claim_id, claim_reference, claim_snapshot_json, assessment_json, "
            "created_by, assignee_id, status, route, priority, risk_probability, amount, expected_loss, reason_codes_json, "
            "sla_due_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f"PENDING-{uuid4().hex}", claim_id, claim_reference, json.dumps(claim, default=str), json.dumps(summary, default=str),
             user_id, assignee_id, status, route["route"], route["priority"], assessment["probability"],
             float(claim.get("ClaimAmount") or 0), assessment["expected_loss"], json.dumps(assessment["reason_codes"]),
             (now + timedelta(hours=SLA_HOURS[route["priority"]])).isoformat(), now.isoformat(), now.isoformat()))
        case_id = cursor.lastrowid
        reference = f"CASE-{now:%Y%m%d}-{case_id:05d}"
        conn.execute("UPDATE review_cases SET case_reference = ? WHERE id = ?", (reference, case_id))
        _event(conn, case_id, user_id, "CREATED", f"{route['route']} · {route['priority']} · " + "; ".join(route["reasons"]),
               None, status)
        if assignee_id != user_id:
            _event(conn, case_id, user_id, "ASSIGNED", f"Assigned to {assignee}")
        if note:
            _event(conn, case_id, user_id, "NOTE", note[:2000])
    return get_case(case_id, user_id)


def list_cases(user_id: int, status: Optional[str] = None, limit: int = 100) -> Dict[str, Any]:
    ensure_tables()
    with _db() as conn:
        names = _names(conn)
        query = "SELECT * FROM review_cases WHERE (created_by = ? OR assignee_id = ?)"
        params: List[Any] = [user_id, user_id]
        if status == "open":
            query += " AND closed_at IS NULL"
        elif status == "closed":
            query += " AND closed_at IS NOT NULL"
        elif status:
            query += " AND status = ?"
            params.append(status)
        rows = [dict(r) for r in conn.execute(query + " ORDER BY id DESC LIMIT ?", (*params, limit))]
    cases = [_public(row, names) for row in rows]
    cases.sort(key=lambda c: (c["closed_at"] is not None, PRIORITY_ORDER[c["priority"]], c["sla_due_at"]))
    return {"cases": cases, "count": len(cases)}


def get_case(case_id: int, user_id: int) -> Dict[str, Any]:
    ensure_tables()
    with _db() as conn:
        case = _row(conn, case_id, user_id)
        names = _names(conn)
        events = [dict(r) for r in conn.execute("SELECT * FROM case_events WHERE case_id = ? ORDER BY id", (case_id,))]
    out = _public(case, names)
    out["assessment"] = json.loads(case.get("assessment_json") or "{}")
    out["events"] = [{**e, "actor": names.get(e["actor_id"], str(e["actor_id"]))} for e in events]
    out["allowed_transitions"] = sorted(TRANSITIONS.get(case["status"], set()))
    return out


def add_note(case_id: int, user_id: int, note: str) -> Dict[str, Any]:
    if not note.strip():
        raise CaseError("Note cannot be empty")
    with _db() as conn:
        _row(conn, case_id, user_id)
        _event(conn, case_id, user_id, "NOTE", note.strip()[:2000])
        conn.execute("UPDATE review_cases SET updated_at = ? WHERE id = ?", (_now().isoformat(), case_id))
    return get_case(case_id, user_id)


def transition(case_id: int, user_id: int, to_status: str, reason: str, evidence: Optional[str] = None) -> Dict[str, Any]:
    if to_status not in STATUSES:
        raise CaseError(f"Unknown status {to_status}")
    if not reason.strip():
        raise CaseError("A reason is required for every status change (SOP-2.2)")
    if to_status == "CLOSED_CONFIRMED_FRAUD" and not (evidence or "").strip():
        raise CaseError("Confirmed fraud needs documentary evidence beyond the screening score (SOP-3.1)", 422)
    with _db() as conn:
        case = _row(conn, case_id, user_id)
        if to_status not in TRANSITIONS.get(case["status"], set()):
            raise CaseError(f"Cannot move a case from {case['status']} to {to_status}", 409)
        now = _now().isoformat()
        closed = to_status in CLOSED
        conn.execute("UPDATE review_cases SET status = ?, updated_at = ?, closed_at = ?, disposition = ?, "
                     "disposition_reason = ? WHERE id = ?",
                     (to_status, now, now if closed else None, to_status if closed else None,
                      reason.strip()[:1000] if closed else None, case_id))
        note = reason.strip()[:1000] + (f" | Evidence: {evidence.strip()[:1000]}" if evidence and evidence.strip() else "")
        _event(conn, case_id, user_id, "STATUS_CHANGE", note, case["status"], to_status)
    return get_case(case_id, user_id)


def assign(case_id: int, user_id: int, username: str) -> Dict[str, Any]:
    with _db() as conn:
        _row(conn, case_id, user_id)
        match = conn.execute("SELECT id FROM users WHERE username = ?", (username.strip().lower(),)).fetchone()
        if not match:
            raise CaseError("Assignee username not found", 404)
        conn.execute("UPDATE review_cases SET assignee_id = ?, updated_at = ? WHERE id = ?",
                     (match["id"], _now().isoformat(), case_id))
        _event(conn, case_id, user_id, "ASSIGNED", f"Assigned to {username.strip().lower()} (SOP-5.1)")
    return get_case(case_id, user_id)


def queue_metrics(user_id: int) -> Dict[str, Any]:
    """Operational KPIs over the reviewer's visible cases."""
    cases = list_cases(user_id, limit=1000)["cases"]
    open_cases = [c for c in cases if c["closed_at"] is None]
    closed = [c for c in cases if c["closed_at"] is not None]
    hours = sorted((datetime.fromisoformat(c["closed_at"]) - datetime.fromisoformat(c["created_at"])).total_seconds() / 3600
                   for c in closed)
    dispositions = {status: sum(c["status"] == status for c in closed) for status in sorted(CLOSED)}
    referred = [c for c in closed if c["route"] != "ROUTINE_REVIEW"]
    confirmed = sum(c["status"] == "CLOSED_CONFIRMED_FRAUD" for c in referred)
    model_flags = [c for c in closed if c["risk_probability"] is not None]
    agree = sum((c["risk_probability"] >= 0.5) == (c["status"] == "CLOSED_CONFIRMED_FRAUD") for c in model_flags)
    return {
        "open": len(open_cases), "closed": len(closed),
        "open_by_priority": {p: sum(c["priority"] == p for c in open_cases) for p in SLA_HOURS},
        "sla_breached": sum(c["sla_breached"] for c in open_cases),
        "amount_at_risk_open": round(sum(c["expected_loss"] or 0 for c in open_cases), 2),
        "median_hours_to_close": round(hours[len(hours) // 2], 2) if hours else None,
        "dispositions": dispositions,
        "referral_precision": round(confirmed / len(referred), 4) if referred else None,
        "model_reviewer_agreement": round(agree / len(model_flags), 4) if model_flags else None,
        "note": "Referral precision = confirmed fraud / closed referred cases (SOP-4.2).",
    }


def export_labels(user_id: int) -> List[Dict[str, Any]]:
    """Closed cases as feedback labels for monitoring (no identifiers beyond the case reference)."""
    rows = []
    for case in list_cases(user_id, status="closed", limit=5000)["cases"]:
        label = {"CLOSED_CONFIRMED_FRAUD": 1, "CLOSED_LEGITIMATE": 0}.get(case["status"])
        rows.append({"case_reference": case["case_reference"], "disposition": case["status"], "label": label,
                     "route": case["route"], "priority": case["priority"], "risk_probability": case["risk_probability"],
                     **{k: case["claim"].get(k) for k in ("ClaimAmount", "PatientIncome", "PatientAge", "ClaimType",
                                                          "ProviderSpecialty", "ClaimSubmissionMethod", "ClaimDate")}})
    return rows
