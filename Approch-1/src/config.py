"""
Configuration and constants for Approach 1: Machine Learning & Decision Model.
All paths are resolved dynamically relative to this file's location.
"""
from pathlib import Path
import os
import math
from dotenv import load_dotenv

# Base paths
SRC_DIR = Path(__file__).resolve().parent
APPROACH_ROOT = SRC_DIR.parent
PROJECT_ROOT = APPROACH_ROOT.parent

# Shell values take priority, then the approach config, then the project config.
load_dotenv(APPROACH_ROOT / ".env")
load_dotenv(PROJECT_ROOT / ".env")

INR_PER_MODEL_UNIT = float(os.getenv('INR_PER_MODEL_UNIT', '83'))
if not math.isfinite(INR_PER_MODEL_UNIT) or INR_PER_MODEL_UNIT <= 0:
    raise ValueError('INR_PER_MODEL_UNIT must be finite and positive')

# Data paths
RAW_DATA_PATH = APPROACH_ROOT / "data" / "raw" / "Health Insurance Fraud Claims.xlsx"
if not RAW_DATA_PATH.exists():
    # Fallback to project root copy if needed
    alt_raw = PROJECT_ROOT / "Health Insurance Fraud Claims.xlsx"
    if alt_raw.exists():
        RAW_DATA_PATH = alt_raw

PROCESSED_DATA_DIR = APPROACH_ROOT / "data" / "processed"
MODELS_DIR = APPROACH_ROOT / "models"
EVALUATION_DIR = APPROACH_ROOT / "evaluation"
LOGS_DIR = APPROACH_ROOT / "logs"
DATABASE_DIR = APPROACH_ROOT / "database"
DATABASE_PATH = APPROACH_ROOT / os.getenv("DATABASE_PATH", "database/claims_decision.db")
PAPER_DIR = APPROACH_ROOT / "paper"
PAPER_FIGURES_DIR = PAPER_DIR / "figures"
WEBAPP_DIR = APPROACH_ROOT / "webapp"

# Ensure directories exist
for d in [PROCESSED_DATA_DIR, MODELS_DIR, EVALUATION_DIR, LOGS_DIR, DATABASE_DIR, PAPER_DIR, PAPER_FIGURES_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Dataset column contracts
ID_COLUMNS = ['ClaimID', 'PatientID', 'ProviderID']
HIGH_CARDINALITY_COLUMNS = ['DiagnosisCode', 'ProcedureCode', 'ProviderLocation']
DATE_COLUMN = 'ClaimDate'
INDIA_METADATA_COLUMNS = ['india_metadata', 'claim_mode', 'policy_type', 'tpa_name',
    'hospital_network_status', 'state', 'state_code', 'pin_code', 'abha_number',
    'aadhaar_number', 'policy_number', 'tpa_claim_number', 'hospital_rohini_id']
DROP_COLUMNS = ID_COLUMNS + HIGH_CARDINALITY_COLUMNS + INDIA_METADATA_COLUMNS + [DATE_COLUMN]

# Leakage control: ClaimStatus is the insurer's post-adjudication decision
LEAKY_COLUMNS = ['ClaimStatus']

TARGET_COLUMN = 'ClaimLegitimacy'
TARGET_MAP = {'Fraud': 1, 'Legitimate': 0}

# 29-Feature Contract (Numeric: 7, Categorical: 6 resulting in 22 one-hot columns)
NUMERIC_FEATURES = [
    'ClaimAmount',
    'PatientAge',
    'PatientIncome',
    'ClaimYear',
    'ClaimMonth',
    'ClaimDayOfWeek',
    'Cluster'
]

# Intake ablation feature set excluding Cluster
INTAKE_NUMERIC_FEATURES = [
    'ClaimAmount',
    'PatientAge',
    'PatientIncome',
    'ClaimYear',
    'ClaimMonth',
    'ClaimDayOfWeek'
]

CATEGORICAL_FEATURES = [
    'PatientGender',
    'ProviderSpecialty',
    'PatientMaritalStatus',
    'PatientEmploymentStatus',
    'ClaimType',
    'ClaimSubmissionMethod'
]

# Expected categories for deterministic one-hot order
CATEGORICAL_CATEGORIES = {
    'PatientGender': ['F', 'M'],
    'ProviderSpecialty': ['Cardiology', 'General Practice', 'Neurology', 'Orthopedics', 'Pediatrics'],
    'PatientMaritalStatus': ['Divorced', 'Married', 'Single', 'Widowed'],
    'PatientEmploymentStatus': ['Employed', 'Retired', 'Student', 'Unemployed'],
    'ClaimType': ['Emergency', 'Inpatient', 'Outpatient', 'Routine'],
    'ClaimSubmissionMethod': ['Online', 'Paper', 'Phone']
}

def _provider_keys(provider: str, *individual_keys: str) -> list[str]:
    pool = os.getenv(f"{provider}_KEY_POOL", "").split(",")
    return list(dict.fromkeys(key.strip() for key in (*pool, *individual_keys) if key.strip()))


# OpenRouter Configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_FALLBACK_KEY = os.getenv("OPENROUTER_FALLBACK_KEY", "")
OPENROUTER_KEY_POOL = _provider_keys("OPENROUTER", OPENROUTER_API_KEY, OPENROUTER_FALLBACK_KEY)

OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
OPENROUTER_FALLBACK_MODEL = os.getenv("OPENROUTER_FALLBACK_MODEL", "nvidia/nemotron-3.5-lightning:free")
OPENROUTER_FREE_MODELS = [
    "openrouter/free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free"
]
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

# Paid OpenRouter slugs are never called unless this is explicitly enabled.
OPENROUTER_ALLOW_PAID = os.getenv("OPENROUTER_ALLOW_PAID", "false").lower() in ("true", "1", "yes")
# At most this many pool keys are tried for one provider after HTTP 401/403.
DECISION_MAX_KEYS_PER_PROVIDER = min(6, max(1, int(os.getenv("DECISION_MAX_KEYS_PER_PROVIDER", "3"))))

# Limit interactive network work; a local decision remains available offline.
# These bound socket inactivity and scheduling, not OS-level DNS resolution.
# Measured on 11 Nov 2026: openrouter/free answered in 13.6 s and Groq in 0.4 s,
# so the earlier 3 s socket limit made every live OpenRouter call time out.
DECISION_REQUEST_TIMEOUT_SECONDS = min(60.0, max(0.5, float(os.getenv("DECISION_REQUEST_TIMEOUT_SECONDS", "25.0"))))
DECISION_TOTAL_BUDGET_SECONDS = min(90.0, max(1.0, float(os.getenv("DECISION_TOTAL_BUDGET_SECONDS", "45.0"))))

# Groq High-Speed Inference Configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_KEY_POOL = _provider_keys("GROQ", GROQ_API_KEY)
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
GROQ_FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-120b")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")

# Google Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_KEY_POOL = _provider_keys("GEMINI", GEMINI_API_KEY)
# gemini-2.0-flash is no longer listed by the Gemini API (checked 11 Nov 2026);
# gemini-3.5-flash-lite is listed and is used through the OpenAI-compatible endpoint.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_BASE_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")

# Fireworks AI Configuration
FIREWORKS_API_KEY = os.getenv("FIREWORKS_API_KEY", "")
FIREWORKS_KEY_POOL = _provider_keys("FIREWORKS", FIREWORKS_API_KEY)
FIREWORKS_MODEL = os.getenv("FIREWORKS_MODEL", "accounts/fireworks/models/gpt-oss-120b")
FIREWORKS_BASE_URL = os.getenv("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")

# Web Application
WEBAPP_HOST = os.getenv("WEBAPP_HOST", "127.0.0.1")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8001"))
WEBAPP_WORKERS = max(1, int(os.getenv('WEBAPP_WORKERS', '1')))
LLM_MAX_CONCURRENCY_PER_WORKER = max(1, int(os.getenv('LLM_MAX_CONCURRENCY_PER_WORKER', '2')))
LLM_CACHE_TTL_SECONDS = max(1, int(os.getenv('LLM_CACHE_TTL_SECONDS', '86400')))
WEBAPP_DEBUG = os.getenv("WEBAPP_DEBUG", "True").lower() in ("true", "1", "yes")

# Authentication. Model-running routes require a signed-in account.
# Server-side session lifetime (hours); the cookie lifetime matches it.
SESSION_TTL_HOURS = min(168.0, max(0.25, float(os.getenv("SESSION_TTL_HOURS", "12"))))
# Show a one-click "demo reviewer" sign-in on localhost. Disable outside a demo.
ENABLE_DEMO_LOGIN = os.getenv("ENABLE_DEMO_LOGIN", "true").lower() in ("true", "1", "yes")
DEMO_LOGIN_USERNAME = os.getenv("DEMO_LOGIN_USERNAME", "dev_auditor")

# Training & Cross Validation Parameters
RANDOM_STATE = 42
CV_FOLDS = 5
TRAIN_RATIO = 0.70
VAL_RATIO = 0.15
TEST_RATIO = 0.15
