"""
Centralized Structured Logging Framework for Approach 1.
=========================================================
Provides unified, thread-safe, high-precision logging across all
ML/DL model pipelines, data preprocessing, decision agents, database
operations, and the FastAPI web service.

Logging Output Destinations:
  1. Console (sys.stdout): Colorized / human-readable structured logs.
  2. File (Approch-1/logs/pipeline.log): Persistent log file for pipeline execution.
  3. File (Approch-1/logs/webapp.log): Persistent log file for web server requests.
  4. File (Approch-1/logs/claims_adjudication.log): Adjudication audit trail.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

import logging
import sys
import os
from pathlib import Path
from typing import Optional

# Resolve base directories
SRC_DIR = Path(__file__).resolve().parent
APPROACH_ROOT = SRC_DIR.parent
LOGS_DIR = APPROACH_ROOT / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_LOG_FILE = LOGS_DIR / "pipeline.log"
WEBAPP_LOG_FILE = LOGS_DIR / "webapp.log"
DECISION_LOG_FILE = LOGS_DIR / "claims_adjudication.log"

# Standard academic log format
DETAILED_FORMAT = (
    "[%(asctime)s] [%(levelname)-8s] [%(name)s:%(funcName)s:%(lineno)d] - %(message)s"
)
CONSOLE_FORMAT = (
    "[%(asctime)s] [%(levelname)-7s] [%(name)s] %(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_INITIALIZED_LOGGERS = set()

def get_logger(
    name: str = "approach1",
    log_file: Optional[Path] = None,
    level: int = logging.INFO
) -> logging.Logger:
    """
    Retrieves or instantiates a configured logger with console and file handlers.
    Ensures idempotency (no duplicate log lines on repeated calls).

    Parameters:
        name: Hierarchical module name (e.g. 'approach1.models.xgboost').
        log_file: Optional target file path. Defaults to LOGS_DIR / 'pipeline.log'.
        level: Logging threshold level (default: logging.INFO).

    Returns:
        Configured logging.Logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid adding duplicate handlers if already configured
    if name in _INITIALIZED_LOGGERS or logger.hasHandlers():
        return logger

    # 1. Console Handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_formatter = logging.Formatter(CONSOLE_FORMAT, datefmt=DATE_FORMAT)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # 2. File Handler (UTF-8 encoded)
    target_file = log_file or DEFAULT_LOG_FILE
    try:
        file_handler = logging.FileHandler(target_file, encoding="utf-8", mode="a")
        file_handler.setLevel(logging.DEBUG)  # File captures detailed debug traces
        file_formatter = logging.Formatter(DETAILED_FORMAT, datefmt=DATE_FORMAT)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except Exception as exc:
        print(f"[LOGGER WARNING] Could not attach file handler for {target_file}: {exc}", file=sys.stderr)

    # Prevent propagation to the root logger to avoid duplicate prints
    logger.propagate = False
    _INITIALIZED_LOGGERS.add(name)

    return logger

def get_webapp_logger(name: str = "approach1.webapp") -> logging.Logger:
    """Specialized logger for FastAPI web application requests and API timing."""
    return get_logger(name=name, log_file=WEBAPP_LOG_FILE, level=logging.INFO)

def get_decision_logger(name: str = "approach1.decision") -> logging.Logger:
    """Specialized logger for LLM and Clinical Heuristic Adjudication decisions."""
    return get_logger(name=name, log_file=DECISION_LOG_FILE, level=logging.INFO)
