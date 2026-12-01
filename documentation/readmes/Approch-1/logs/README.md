# Approach 1 Execution & Adjudication Telemetry Logs (`Approch-1/logs/`)

## 1. Directory Overview

This directory contains rotating log files and execution traces emitted during pipeline training, HTTP portal execution, and clinical LLM adjudication.

---

## 2. Log File Inventory

- `claims_adjudication.log` (`212,531` bytes): Forensic log recording individual clinical decisions, OpenRouter/Groq/Fireworks API fallback cascades, masked keys, Indian Agentic cohort adjudication traces, and reasoning generation timings.
- `pipeline.log` (`96,171` bytes): Master training execution trace recording cross-validation splits, threshold sweeps, and calibration checks.
- `pipeline_run_*.log`: Timestamped archival runs of the training pipeline (`pipeline_run_20260913-032235.log`, `pipeline_run_20260913-044429.log`).
- `training_metrics.json` (`3,946` bytes): Structured performance summary emitted at the end of pipeline runs.
- `webapp.log` (`92,449` bytes): HTTP access logs, auth/chat events, document verification events, and dossier download traces from `webapp/app.py`.
- Additional validation & benchmark logs present in this directory: `cross_paradigm_validation.log`, `notebook_execution.log`, `seed_submission.log`, `submission_training.log`, and `latency_submission.log` (byte sizes grow on subsequent validation/server runs).
