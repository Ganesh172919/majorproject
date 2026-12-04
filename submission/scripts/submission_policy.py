"""Shared release privacy rules. Never print a matched secret value."""
from __future__ import annotations

from fnmatch import fnmatchcase
from pathlib import PurePosixPath
import re
from io import BytesIO
from zipfile import BadZipFile, ZipFile

PRIVATE_PATTERNS = (
    "Health Insurance Fraud Claims.xlsx", "Approch-1/data/raw/*.xlsx",
    "Approch-1/data/processed/X_*", "Approch-1/data/processed/y_*",
    "Approch-2-DL/results/processed/X_*", "Approch-2-DL/results/processed/y_*",
    "submission/data/*", "submission/results/predictions.csv",
    "submission/results/analysis.json", "Approch-1/evaluation/cross_paradigm_validation.json",
)
PRIVATE_DIRS = {".git", ".agents", ".kiro", ".build", ".venv", "venv", "env",
                ".submission-venv", "node_modules", "__pycache__", ".pytest_cache",
                "backups", "dossiers", "uploads", "exports", "private", "logs", "benchmark_bills_inr"}
PRIVATE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".db", ".sqlite", ".sqlite3", ".har"}
SECRET_PATTERNS = {
    "google_api_key": re.compile(rb"AIza[0-9A-Za-z_-]{30,}"),
    "api_key": re.compile(rb"sk-(?:proj-|or-v1-)?[A-Za-z0-9_-]{32,}"),
    "github_token": re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})"),
    "groq_key": re.compile(rb"gsk_[A-Za-z0-9]{30,}"),
    "aws_access_key": re.compile(rb"(?:AKIA|ASIA)[A-Z0-9]{16}"),
    "private_key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


def private_reason(name: str) -> str | None:
    path = PurePosixPath(name.replace("\\", "/"))
    lower = path.name.lower()
    if path.is_absolute() or ".." in path.parts or any(":" in part for part in path.parts):
        return "unsafe archive path"
    # Baseline Markdown describes these directories; it is immutable public
    # documentation, not the runtime data in the similarly named directories.
    if path.parts and path.parts[0] == "documentation" and path.suffix.lower() == ".md":
        return None
    if any(part.lower() in PRIVATE_DIRS for part in path.parts):
        return "local/private directory"
    if lower.startswith(".env") and lower != ".env.example":
        return "local environment credentials"
    if path.suffix.lower() in PRIVATE_SUFFIXES or any(lower.endswith(x) for x in
            (".db-wal", ".db-shm", ".db-journal", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal",
             ".sqlite3-wal", ".sqlite3-shm", ".sqlite3-journal")):
        return "private key, database or captured traffic"
    if (lower.startswith(("credentials", "service-account", "id_rsa", "id_ed25519",
                          "auth-state", "storage-state", "storage_state", "cookies", "major-investigation-"))
            or lower.endswith('.load-users.json') or lower in {".npmrc", ".pypirc"}):
        return "credential/session file"
    if any(fnmatchcase(path.as_posix(), pattern) for pattern in PRIVATE_PATTERNS):
        return "claims source or row-level derivative"
    return None


def secret_findings(name: str, data: bytes, depth: int = 0) -> list[dict]:
    """Scan content and compressed documents, returning types/paths, never values."""
    findings = [{"path": name, "reason": kind} for kind, pattern in SECRET_PATTERNS.items()
                if pattern.search(data)]
    suffix = PurePosixPath(name).suffix.lower()
    if suffix in {".zip", ".docx", ".pptx", ".xlsx"}:
        if depth >= 4:
            return findings + [{"path": name, "reason": "nested archive depth limit"}]
        try:
            with ZipFile(BytesIO(data)) as archive:
                if sum(info.file_size for info in archive.infolist()) > 512 * 1024 * 1024:
                    return findings + [{"path": name, "reason": "archive scan size limit"}]
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    reason = private_reason(info.filename)
                    child = name + "!" + info.filename
                    if reason:
                        findings.append({"path": child, "reason": reason})
                    findings.extend(secret_findings(child, archive.read(info), depth + 1))
        except (BadZipFile, RuntimeError):
            findings.append({"path": name, "reason": "unreadable/encrypted archive"})
    elif suffix == ".pdf":
        import pymupdf as fitz
        with fitz.open(stream=data, filetype="pdf") as pdf:
            extracted = "\n".join(page.get_text() for page in pdf).encode("utf-8")
            findings.extend({"path": name, "reason": kind} for kind, pattern in SECRET_PATTERNS.items()
                            if pattern.search(extracted))
    return findings
