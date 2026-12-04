"""
Local SQLite Database Management & Adjudication Audit Framework.
================================================================
Manages persistent local storage for healthcare claims fraud adjudication in Approach 1.
Implements relational integrity across user personas, raw claim billing records,
multi-model ML/DL prediction logs, local XAI feature attributions, and final
expert adjudication decision audits.

Database Schema Entities:
-------------------------
1. `users`:
   Auditor personas including Chief Medical Officer, Senior SIU Investigator,
   Claims Specialist, and Test Compliance Auditor.
2. `claims`:
   Itemized patient demographic, clinical, and billing parameters (PatientAge,
   PatientIncome, ProviderSpecialty, ClaimAmount, Cluster, etc.).
3. `evaluations`:
   High-precision telemetry from all 6 ML/DL classifiers (Logistic Regression,
   Random Forest, XGBoost, SVM, HistGradientBoosting, DenseMLP) capturing
   calibrated posterior probability, threshold cutoff, predicted class, and latency.
4. `adjudication_audits`:
   Immutable SIU compliance ledger storing the final adjudication verdict,
   confidence score, engine routing, clinical justification, financial risk assessment,
   flagged fraud indicators, and recommended remediation protocols.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, List, Optional, Tuple
import hashlib
import hmac
import secrets
import sqlite3
import json
import os
from contextlib import closing
from threading import BoundedSemaphore
from datetime import datetime, timedelta, timezone
from .config import DATABASE_PATH, SESSION_TTL_HOURS
from .logger import get_logger

# OWASP (2023+) recommends >= 600,000 PBKDF2-HMAC-SHA256 iterations. Older rows
# used 120,000 in the "salt$hex" format; they still verify and are re-hashed
# with the stronger setting the next time that user signs in.
PBKDF2_ITERATIONS = 600_000
LEGACY_PBKDF2_ITERATIONS = 120_000
AUTH_HASH_CONCURRENCY = int(os.getenv('AUTH_HASH_CONCURRENCY', '1'))
if not 1 <= AUTH_HASH_CONCURRENCY <= 16:
    raise ValueError('AUTH_HASH_CONCURRENCY must be between 1 and 16 per portal worker')
_hash_slots = BoundedSemaphore(AUTH_HASH_CONCURRENCY)


def _pbkdf2(password: str, salt_hex: str, iterations: int) -> str:
    # Sync routes already run off the event loop. Bound CPU contention separately
    # from FastAPI's general thread pool; never lower the password work factor.
    with _hash_slots:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), iterations).hex()


def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash password as ``pbkdf2_sha256$iterations$salt$digest`` (16-byte salt)."""
    salt_hex = salt or secrets.token_hex(16)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${_pbkdf2(password, salt_hex, PBKDF2_ITERATIONS)}"


def password_needs_rehash(stored_hash: Optional[str]) -> bool:
    return not (stored_hash or "").startswith(f"pbkdf2_sha256${PBKDF2_ITERATIONS}$")


def verify_password(password: str, stored_hash: Optional[str]) -> bool:
    """Verify a password against either the current or the legacy hash format."""
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$")
    if len(parts) == 4 and parts[0] == "pbkdf2_sha256" and parts[1].isdigit():
        _, iterations, salt_hex, expected_hex = parts
        candidate = _pbkdf2(password, salt_hex, int(iterations))
    elif len(parts) == 2:
        salt_hex, expected_hex = parts
        candidate = _pbkdf2(password, salt_hex, LEGACY_PBKDF2_ITERATIONS)
    else:
        return False
    return hmac.compare_digest(candidate, expected_hex)


_DUMMY_HASH = f"pbkdf2_sha256${PBKDF2_ITERATIONS}${'0' * 32}${'0' * 64}"


def hash_session_token(token: str) -> str:
    """Only a SHA-256 digest of the session token is stored, so a copied
    database file cannot be used to impersonate a signed-in user."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_session() -> Tuple[str, str, str]:
    """Return (raw token for the cookie, stored digest, expiry ISO timestamp)."""
    token = secrets.token_urlsafe(32)
    expires = (datetime.now(timezone.utc) + timedelta(hours=SESSION_TTL_HOURS)).isoformat(timespec="seconds")
    return token, hash_session_token(token), expires

# Module-level structured logger
logger = get_logger("approach1.database")


def get_connection() -> sqlite3.Connection:
    """
    Returns an active SQLite connection configured with sqlite3.Row factory
    for dictionary-like column access.

    Returns:
        sqlite3.Connection object.
    """
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH, timeout=30.0, isolation_level='IMMEDIATE')
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initializes database schema, creating tables and secondary indices if not present.
    Guarantees idempotency across application restarts.
    """
    logger.info(f"Verifying SQLite schema at {DATABASE_PATH}...")
    conn = get_connection()
    from .database_integrity import preserve_legacy_orphans
    repaired = preserve_legacy_orphans(conn, DATABASE_PATH)
    if repaired['quarantined']:
        logger.warning('Preserved %d legacy orphan audit/evaluation rows in private quarantine after a database backup', repaired['quarantined'])
    conn.execute('PRAGMA journal_mode = WAL')
    conn.execute('BEGIN IMMEDIATE')
    cursor = conn.cursor()

    # 1. Users / Personas table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL,
        email TEXT NOT NULL,
        password_hash TEXT,
        session_token TEXT,
        last_login TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Migrate users table if created before authentication columns existed
    cursor.execute("PRAGMA table_info(users);")
    user_cols = [col[1] for col in cursor.fetchall()]
    if "password_hash" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN password_hash TEXT;")
    if "session_token" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN session_token TEXT;")
    if "last_login" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN last_login TIMESTAMP;")
    if "session_expires_at" not in user_cols:
        cursor.execute("ALTER TABLE users ADD COLUMN session_expires_at TIMESTAMP;")

    # 2. Claims table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS claims (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        claim_reference TEXT UNIQUE NOT NULL,
        user_id INTEGER,
        patient_age INTEGER NOT NULL,
        patient_gender TEXT NOT NULL,
        patient_income REAL NOT NULL,
        patient_marital_status TEXT NOT NULL,
        patient_employment_status TEXT NOT NULL,
        provider_specialty TEXT NOT NULL,
        claim_type TEXT NOT NULL,
        claim_submission_method TEXT NOT NULL,
        claim_amount REAL NOT NULL,
        claim_date TEXT NOT NULL,
        cluster INTEGER DEFAULT 0,
        ground_truth_label INTEGER DEFAULT 0,
        is_mock_sample INTEGER DEFAULT 0,
        billing_pdf_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    );
    """)

    # Check and migrate claims columns if needed
    cursor.execute("PRAGMA table_info(claims);")
    columns = [col[1] for col in cursor.fetchall()]
    if "billing_pdf_path" not in columns:
        logger.info("Migrating SQLite schema: adding 'billing_pdf_path' to claims table...")
        cursor.execute("ALTER TABLE claims ADD COLUMN billing_pdf_path TEXT;")
    from .india_metadata import METADATA_COLUMNS
    for extra_col in ("patient_name", "hospital_name", "physician_name", "city", "agentic_audit_json", *METADATA_COLUMNS):
        if extra_col not in columns:
            cursor.execute(f"ALTER TABLE claims ADD COLUMN {extra_col} TEXT;")

    # 3. Model evaluations table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        claim_id INTEGER NOT NULL,
        model_name TEXT NOT NULL,
        fraud_probability REAL NOT NULL,
        predicted_class INTEGER NOT NULL,
        threshold REAL NOT NULL,
        latency_ms REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (claim_id) REFERENCES claims (id)
    );
    """)

    # 4. Adjudication decision audits table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS adjudication_audits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        claim_id INTEGER NOT NULL,
        verdict TEXT NOT NULL,
        confidence_score REAL NOT NULL,
        engine TEXT NOT NULL,
        clinical_reasoning TEXT NOT NULL,
        financial_risk_assessment TEXT NOT NULL,
        flagged_indicators_json TEXT,
        recommended_actions_json TEXT,
        xai_attributions_json TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (claim_id) REFERENCES claims (id)
    );
    """)

    # Run telemetry columns: which engine actually answered and the stage log
    # shown in the website's execution-log boxes (no keys or patient names).
    cursor.execute("PRAGMA table_info(adjudication_audits);")
    audit_cols = [col[1] for col in cursor.fetchall()]
    for extra_col in ("decision_source", "model_used", "run_log_json"):
        if extra_col not in audit_cols:
            cursor.execute(f"ALTER TABLE adjudication_audits ADD COLUMN {extra_col} TEXT;")

    # Performance indices
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_claims_ref ON claims(claim_reference);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_claims_user ON claims(user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_eval_claim ON evaluations(claim_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_claim ON adjudication_audits(claim_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_session ON users(session_token);")

    from .runtime_state import initialize
    initialize(conn)
    from .privacy import initialize as initialize_privacy
    initialize_privacy(conn)
    conn.commit()
    conn.close()
    logger.info("SQLite database schema verified and indexed successfully.")


_DEMO_REVIEWERS = (
        ("dr_sarah_chen", "Dr. Sarah Chen, MD", "Chief Medical Officer & Clinical Reviewer", "sarah.chen@healthaudit.org"),
        ("marcus_vance", "Marcus Vance, CFE", "Senior SIU Fraud Investigator", "m.vance@insurance-siu.com"),
        ("elena_rodriguez", "Elena Rodriguez", "Senior Claims Adjudication Specialist", "e.rodriguez@claims-ops.com"),
        ("dev_auditor", "Test Automation Auditor", "Quality Assurance & Compliance", "qa-audit@system.local"),
)
_DEMO_STUDENT_LEADS = (
        ("ganesh", "J. Ganesh (23BDS024)", "Approach 1 Lead (Classical ML & XAI)", "23bds024@iiitdwd.ac.in"),
        ("jagadeshwar", "M. Jagadeshwar (23BDS033)", "Approach 2 & Full-Stack Lead", "23bds033@iiitdwd.ac.in"),
        ("varshith", "B. Varshith (23BDS011)", "Approach 3 Lead (Agentic AI)", "23bds011@iiitdwd.ac.in"),
)
DEMO_ACCOUNT_NAMES = frozenset(row[0] for row in _DEMO_REVIEWERS + _DEMO_STUDENT_LEADS)


def seed_sample_users():
    """Seeds realistic healthcare auditor personas and student research leads for role-based simulation."""
    conn = get_connection()
    cursor = conn.cursor()

    default_pw_hash = hash_password("HealthFraud@2026")
    for username, name, role, email in _DEMO_REVIEWERS:
        cursor.execute("""
        INSERT OR IGNORE INTO users (username, full_name, role, email, password_hash)
        VALUES (?, ?, ?, ?, ?)
        """, (username, name, role, email, default_pw_hash))
        cursor.execute("""
        UPDATE users SET password_hash = ? WHERE username = ? AND (password_hash IS NULL OR password_hash = '')
        """, (default_pw_hash, username))

    student_pw_hash = hash_password("iiitdwd2026")
    for username, name, role, email in _DEMO_STUDENT_LEADS:
        cursor.execute("""
        INSERT OR IGNORE INTO users (username, full_name, role, email, password_hash)
        VALUES (?, ?, ?, ?, ?)
        """, (username, name, role, email, student_pw_hash))
        cursor.execute("""
        UPDATE users SET password_hash = ? WHERE username = ? AND (password_hash IS NULL OR password_hash = '')
        """, (student_pw_hash, username))

    conn.commit()
    conn.close()
    logger.info("Seeded %d user personas into SQLite database.", len(DEMO_ACCOUNT_NAMES))


def save_claim(
    claim_data: Dict[str, Any],
    user_id: Optional[int] = 1,
    is_mock: int = 0,
    billing_pdf_path: Optional[str] = None,
    agentic_audit: Optional[Dict[str, Any]] = None
) -> int:
    """
    Inserts or replaces a claim billing record and returns its unique primary key ID.

    Parameters:
        claim_data: Dictionary of claim fields.
        user_id: ID of the submitting user persona.
        is_mock: Flag indicating benchmark cohort (1=Core 100, 2=Indian Agentic 50).
        billing_pdf_path: Relative or absolute path to generated billing statement PDF.
        agentic_audit: Optional Approach-3 multi-stage agentic audit dict.

    Returns:
        Integer primary key `id`.
    """
    from .india_metadata import IndiaMetadata, METADATA_COLUMNS
    metadata = IndiaMetadata.model_validate(claim_data.get('india_metadata') or {}).model_dump()
    conn = get_connection()
    cursor = conn.cursor()

    ref = claim_data.get("claim_reference") or f"CLM-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')[:21]}"
    pdf_path = billing_pdf_path or claim_data.get("billing_pdf_path")
    agentic_json = json.dumps(agentic_audit) if agentic_audit else claim_data.get("agentic_audit_json")

    cursor.execute("""
    INSERT INTO claims (
        claim_reference, user_id, patient_age, patient_gender, patient_income,
        patient_marital_status, patient_employment_status, provider_specialty,
        claim_type, claim_submission_method, claim_amount, claim_date,
        cluster, ground_truth_label, is_mock_sample, billing_pdf_path,
        patient_name, hospital_name, physician_name, city, agentic_audit_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(claim_reference) DO UPDATE SET
        user_id=excluded.user_id, patient_age=excluded.patient_age, patient_gender=excluded.patient_gender,
        patient_income=excluded.patient_income, patient_marital_status=excluded.patient_marital_status,
        patient_employment_status=excluded.patient_employment_status, provider_specialty=excluded.provider_specialty,
        claim_type=excluded.claim_type, claim_submission_method=excluded.claim_submission_method,
        claim_amount=excluded.claim_amount, claim_date=excluded.claim_date, cluster=excluded.cluster,
        ground_truth_label=excluded.ground_truth_label, is_mock_sample=excluded.is_mock_sample,
        billing_pdf_path=excluded.billing_pdf_path, patient_name=excluded.patient_name,
        hospital_name=excluded.hospital_name, physician_name=excluded.physician_name,
        city=excluded.city, agentic_audit_json=excluded.agentic_audit_json
    RETURNING id
    """, (
        ref,
        user_id,
        int(claim_data.get("PatientAge", 45)),
        str(claim_data.get("PatientGender", "F")),
        float(claim_data.get("PatientIncome", 50000.0)),
        str(claim_data.get("PatientMaritalStatus", "Married")),
        str(claim_data.get("PatientEmploymentStatus", "Employed")),
        str(claim_data.get("ProviderSpecialty", "General Practice")),
        str(claim_data.get("ClaimType", "Routine")),
        str(claim_data.get("ClaimSubmissionMethod", "Online")),
        float(claim_data.get("ClaimAmount", 1200.0)),
        str(claim_data.get("ClaimDate", datetime.now().strftime("%Y-%m-%d"))),
        int(claim_data.get("Cluster", 0)),
        int(claim_data.get("ground_truth_label", 0)),
        is_mock,
        pdf_path,
        claim_data.get("patient_name"),
        claim_data.get("hospital_name"),
        claim_data.get("physician_name"),
        claim_data.get("city"),
        agentic_json,
    ))

    claim_id = cursor.fetchone()[0]
    cursor.execute('UPDATE claims SET ' + ', '.join(f'{field}=?' for field in METADATA_COLUMNS) + ' WHERE id=?',
                   tuple(metadata[field] for field in METADATA_COLUMNS) + (claim_id,))
    conn.commit()
    conn.close()
    logger.debug(f"Persisted claim record with ref='{ref}' -> ID={claim_id}")
    return claim_id


def save_evaluation(
    claim_id: int,
    model_name: str,
    probability: float,
    predicted_class: int,
    threshold: float,
    latency_ms: float
):
    """
    Logs an individual ML model prediction to the evaluations table.

    Parameters:
        claim_id: Foreign key referencing claims.id.
        model_name: Classifier name.
        probability: Posterior fraud probability.
        predicted_class: Binary flag (0 or 1).
        threshold: Decision threshold cutoff.
        latency_ms: Inference execution time in milliseconds.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO evaluations (claim_id, model_name, fraud_probability, predicted_class, threshold, latency_ms)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (claim_id, model_name, probability, predicted_class, threshold, latency_ms))
    conn.commit()
    conn.close()


def save_adjudication_audit(
    claim_id: int,
    decision_data: Dict[str, Any],
    xai_data: Optional[Dict[str, Any]] = None,
    run_log: Optional[Dict[str, Any]] = None,
):
    """
    Logs the final Decision Model verdict, explanation, and SIU recommendations.

    Parameters:
        claim_id: Foreign key referencing claims.id.
        decision_data: Dictionary returned by ClaimDecisionModel.
        xai_data: Optional XAI feature attributions.
        run_log: Optional stage timings and provider attempts for this run.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO adjudication_audits (
        claim_id, verdict, confidence_score, engine,
        clinical_reasoning, financial_risk_assessment,
        flagged_indicators_json, recommended_actions_json,
        xai_attributions_json, decision_source, model_used, run_log_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        claim_id,
        # A missing verdict must never read as an approval.
        decision_data.get("verdict", "FLAGGED_FOR_INVESTIGATION"),
        float(decision_data.get("confidence_score", 0.0)),
        decision_data.get("engine", "Clinical Heuristic"),
        decision_data.get("clinical_reasoning", ""),
        decision_data.get("financial_risk_assessment", ""),
        json.dumps(decision_data.get("flagged_indicators", [])),
        json.dumps(decision_data.get("recommended_actions", [])),
        json.dumps(xai_data if xai_data else {}),
        decision_data.get("decision_source"),
        decision_data.get("model_used"),
        json.dumps(run_log, default=str) if run_log else None,
    ))
    conn.commit()
    conn.close()
    logger.debug(f"Logged adjudication audit for claim ID={claim_id} | Verdict={decision_data.get('verdict')}")


def get_recent_claims(limit: int = 50, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Fetches recent claims with their latest decision audit.

    With ``user_id`` only that user's own submissions are returned; the
    audit-ledger table in the website is per-account.
    """
    conn = get_connection()
    cursor = conn.cursor()
    where = "WHERE c.user_id = ? AND c.is_mock_sample = 0" if user_id is not None else ""
    query = f"""
    SELECT c.id, c.claim_reference, c.user_id, c.patient_age, c.patient_gender, c.patient_income,
           c.provider_specialty, c.claim_type, c.claim_submission_method, c.claim_amount, c.claim_date,
           c.cluster, c.is_mock_sample, c.created_at,
           a.verdict, a.confidence_score, a.engine, a.decision_source, a.created_at as audit_date
    FROM claims c
    LEFT JOIN adjudication_audits a ON a.id = (
        SELECT MAX(id) FROM adjudication_audits WHERE claim_id = c.id
    )
    {where}
    ORDER BY c.id DESC
    LIMIT ?
    """
    cursor.execute(query, ((user_id, limit) if user_id is not None else (limit,)))
    rows = cursor.fetchall()
    claims = [dict(r) for r in rows]
    conn.close()
    return claims


def get_all_benchmark_claims(include_indian: bool = True) -> List[Dict[str, Any]]:
    """Fetches benchmark claims (Core 100 + optionally 50 Indian Agentic AI cases)."""
    conn = get_connection()
    cursor = conn.cursor()
    where_clause = "c.is_mock_sample IN (1, 2)" if include_indian else "c.is_mock_sample = 1"
    query = f"""
    SELECT c.*, a.verdict, a.confidence_score, a.engine, a.clinical_reasoning,
           a.financial_risk_assessment, a.flagged_indicators_json, a.recommended_actions_json
    FROM claims c
    LEFT JOIN adjudication_audits a ON a.id = (
        SELECT MAX(id) FROM adjudication_audits WHERE claim_id = c.id
    )
    WHERE {where_clause}
    ORDER BY c.is_mock_sample ASC, c.id ASC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    claims = [dict(r) for r in rows]
    conn.close()
    return claims


def get_indian_agentic_claims() -> List[Dict[str, Any]]:
    """Fetches the 50 extra Indian real-data Agentic AI benchmark claims."""
    conn = get_connection()
    cursor = conn.cursor()
    query = """
    SELECT c.*, a.verdict, a.confidence_score, a.engine, a.clinical_reasoning,
           a.financial_risk_assessment, a.flagged_indicators_json, a.recommended_actions_json
    FROM claims c
    LEFT JOIN adjudication_audits a ON a.id = (
        SELECT MAX(id) FROM adjudication_audits WHERE claim_id = c.id
    )
    WHERE c.is_mock_sample = 2
    ORDER BY c.id ASC
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    claims = [dict(r) for r in rows]
    conn.close()
    return claims


def get_claim_details(claim_id: Any) -> Optional[Dict[str, Any]]:
    """Fetches full claim profile, ML evaluations, and audit verdict by integer ID or claim reference."""
    conn = get_connection()
    cursor = conn.cursor()

    if isinstance(claim_id, int) or (isinstance(claim_id, str) and claim_id.isdigit()):
        cursor.execute("SELECT * FROM claims WHERE id = ?", (int(claim_id),))
    else:
        ref_raw = str(claim_id).strip()
        ref_clean = ref_raw.replace("BILL-", "")
        cursor.execute("SELECT * FROM claims WHERE claim_reference = ? OR claim_reference = ?", (ref_raw, ref_clean))
    claim_row = cursor.fetchone()
    if not claim_row:
        conn.close()
        return None
    claim = dict(claim_row)
    if claim.get("agentic_audit_json"):
        try:
            claim["agentic_audit"] = json.loads(claim["agentic_audit_json"])
        except Exception:
            claim["agentic_audit"] = None

    cursor.execute("SELECT * FROM evaluations WHERE claim_id = ?", (claim_id,))
    eval_rows = cursor.fetchall()
    claim['evaluations'] = [dict(r) for r in eval_rows]

    cursor.execute("SELECT * FROM adjudication_audits WHERE claim_id = ? ORDER BY id DESC LIMIT 1", (claim_id,))
    audit_row = cursor.fetchone()
    if audit_row:
        audit = dict(audit_row)
        audit['flagged_indicators'] = json.loads(audit['flagged_indicators_json'] or '[]')
        audit['recommended_actions'] = json.loads(audit['recommended_actions_json'] or '[]')
        audit['xai_attributions'] = json.loads(audit['xai_attributions_json'] or '{}')
        audit['run_log'] = json.loads(audit['run_log_json']) if audit.get('run_log_json') else None
        claim['adjudication_audit'] = audit
    else:
        claim['adjudication_audit'] = None

    conn.close()
    return claim


def get_users() -> List[Dict[str, Any]]:
    """Returns list of registered user personas."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, full_name, role, email FROM users ORDER BY id ASC")
    users = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return users


def create_user_account(
    username: str,
    full_name: str,
    email: str,
    password: str,
    role: str = "Healthcare Fraud Analyst",
    *, sign_in: bool = True, consent_choices: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create an account and issue a session only when the caller requests one."""
    clean_user = username.strip().lower().replace(" ", "_")
    clean_email = email.strip().lower()
    if not clean_user or len(clean_user) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if not clean_email or "@" not in clean_email:
        raise ValueError("A valid email address is required.")
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    pw_hash = hash_password(password)
    token, token_digest, expires_at = _new_session() if sign_in else (None, None, None)
    last_login = datetime.now(timezone.utc).isoformat() if sign_in else None
    with closing(get_connection()) as conn, conn:
        # Serialize the duplicate-email check and insert across concurrent signups.
        conn.execute("BEGIN IMMEDIATE")
        duplicate = conn.execute("SELECT id FROM users WHERE username = ? OR email = ?", (clean_user, clean_email))
        if duplicate.fetchone():
            raise ValueError("An account with this username or email already exists.")
        user_id = conn.execute(
            """
            INSERT INTO users (username, full_name, role, email, password_hash, last_login)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (clean_user, full_name.strip() or clean_user, role.strip() or "Healthcare Fraud Analyst", clean_email,
             pw_hash, last_login),
        ).lastrowid
        if sign_in:
            from .runtime_state import insert_session
            insert_session(conn, user_id, token_digest, expires_at)
        if consent_choices is not None:
            from .privacy import record_registration_consents
            record_registration_consents(conn, user_id, consent_choices)
    return {
        "id": user_id,
        "username": clean_user,
        "full_name": full_name.strip() or clean_user,
        "role": role.strip() or "Healthcare Fraud Analyst",
        "email": clean_email,
        "session_token": token,
    }


def authenticate_user(identifier: str, password: str, *, allow_demo: bool = True) -> Optional[Dict[str, Any]]:
    """Authenticate by username or email and return safe profile + session token."""
    key = identifier.strip().lower()
    if not key or not password:
        return None

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, username, full_name, role, email, password_hash FROM users WHERE LOWER(username) = ? OR LOWER(email) = ?",
            (key, key),
        ).fetchone()
    finally:
        # Do not retain a SQLite reader while a bounded PBKDF job is queued.
        # Session issuance below rechecks the credential inside its short write.
        conn.close()
    if not row:
        # Spend the same hashing time for unknown accounts so response timing
        # does not reveal which usernames exist.
        verify_password(password, _DUMMY_HASH)
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    if not allow_demo and row["username"] in DEMO_ACCOUNT_NAMES:
        return None

    upgraded = hash_password(password) if password_needs_rehash(row["password_hash"]) else None
    return start_user_session(row["id"], expected_password_hash=row["password_hash"], replacement_password_hash=upgraded)


def start_user_session(user_id: int, *, expected_password_hash: Optional[str] = None,
                       replacement_password_hash: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Issue an independent session without invalidating other devices."""
    token, token_digest, expires_at = _new_session()
    now_iso = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('BEGIN IMMEDIATE')
        if expected_password_hash is None:
            cursor.execute("SELECT id, username, full_name, role, email FROM users WHERE id = ?", (user_id,))
        else:
            cursor.execute("SELECT id, username, full_name, role, email FROM users WHERE id = ? AND password_hash = ?", (user_id,expected_password_hash))
        row = cursor.fetchone()
        if row:
            from .runtime_state import insert_session
            if replacement_password_hash is not None:
                cursor.execute('UPDATE users SET password_hash=? WHERE id=?', (replacement_password_hash,user_id))
            insert_session(conn, user_id, token_digest, expires_at)
            cursor.execute('UPDATE users SET last_login=? WHERE id=?', (now_iso,user_id))
        conn.commit()
    finally:
        conn.close()
    if not row:
        return None
    return {**dict(row), "session_token": token, "session_expires_at": expires_at}


def get_user_id_by_username(username: str) -> Optional[int]:
    conn = get_connection()
    row = conn.execute("SELECT id FROM users WHERE username = ?", (username.strip().lower(),)).fetchone()
    conn.close()
    return int(row["id"]) if row else None


def get_user_by_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """Lookup the signed-in user from a bearer/cookie token, honouring expiry."""
    if not token or len(token) > 256:
        return None
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT u.id, u.username, u.full_name, u.role, u.email, u.last_login, s.expires_at_utc AS session_expires_at, s.id AS session_id, s.last_seen_at_utc "
        "FROM users u JOIN user_sessions s ON s.user_id=u.id WHERE s.token_hash = ?",
        (hash_session_token(token),),
    )
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    user = dict(row)
    expires = user.get("session_expires_at")
    try:
        if not expires or datetime.fromisoformat(str(expires)) < datetime.now(timezone.utc):
            conn.close()
            return None
    except ValueError:
        conn.close()
        return None
    seen = datetime.fromisoformat(user.pop('last_seen_at_utc'))
    if (datetime.now(timezone.utc)-seen).total_seconds() >= 60:
        conn.execute('UPDATE user_sessions SET last_seen_at_utc=? WHERE id=?', (datetime.now(timezone.utc).isoformat(timespec='seconds'),user['session_id']))
        conn.commit()
    conn.close()
    user.pop('session_id', None)
    return user


def invalidate_session(token: Optional[str]) -> None:
    """Clear active session token on logout."""
    if not token:
        return
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_sessions WHERE token_hash = ?",
                   (hash_session_token(token),))
    conn.commit()
    conn.close()


def get_claims_by_user(user_id: int, limit: int = 50, before_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Return all claims and complete model answers submitted by a specific user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT c.*, a.verdict, a.confidence_score, a.engine, a.clinical_reasoning,
               a.financial_risk_assessment, a.flagged_indicators_json, a.recommended_actions_json,
               a.xai_attributions_json, a.decision_source, a.model_used, a.run_log_json,
               a.created_at AS audit_date
        FROM claims c
        LEFT JOIN adjudication_audits a ON a.id = (
            SELECT MAX(id) FROM adjudication_audits WHERE claim_id = c.id
        )
        WHERE c.user_id = ? AND c.is_mock_sample = 0 AND c.id < ?
        ORDER BY c.id DESC
        LIMIT ?
        """,
        (user_id, before_id or 9223372036854775807, min(200, max(1, limit))),
    )
    rows = cursor.fetchall()
    results: List[Dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        cursor.execute(
            "SELECT model_name, fraud_probability, predicted_class, threshold, latency_ms FROM evaluations WHERE claim_id = ?",
            (item["id"],),
        )
        item["evaluations"] = [dict(ev) for ev in cursor.fetchall()]
        for jkey, outkey, fallback in (
            ("flagged_indicators_json", "flagged_indicators", []),
            ("recommended_actions_json", "recommended_actions", []),
            ("xai_attributions_json", "xai_attributions", {}),
            ("agentic_audit_json", "agentic_audit", None),
            ("run_log_json", "run_log", None),
        ):
            try:
                item[outkey] = json.loads(item[jkey]) if item.get(jkey) else fallback
            except Exception:
                item[outkey] = fallback
        results.append(item)
    conn.close()
    return results
