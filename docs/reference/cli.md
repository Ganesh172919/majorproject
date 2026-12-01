---
title: "CLI Reference: Automation and Verification Scripts"
description: Complete command-line synopsis, options, arguments, and exit codes for all automation, training, and testing scripts.
quadrant: reference
audience: [developer, operator, maintainer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["submission/START_DEMO.ps1", "Approch-1/scripts/browser_verify_complete_suite.py", "scripts/docs/check-no-deletions.py"]
---

# CLI Reference: Automation and Verification Scripts

This document details the command-line interfaces for all automation, testing, and operational scripts in the repository.

---

## 1. Unified Platform Launcher

### `submission/START_DEMO.ps1`
Launches the full platform demonstration.
- **Synopsis:** `.\submission\START_DEMO.ps1 [-IncludeLegacyStack] [-Production]`
- **Parameters:**
  - `-IncludeLegacyStack`: Outputs instructions for running microservices in independent terminal tabs.
  - `-Production`: Disables demo login (`ENABLE_DEMO_LOGIN=false`) and restricts binds to loopback.
- **Exit Code:** `0` on normal termination (`Ctrl+C`).

---

## 2. Documentation & Quality Gate Scripts

### `scripts/docs/check-no-deletions.py` (and `.sh`)
Enforces preservation rule R1 by asserting that no baseline documentation file has been removed or modified.
- **Synopsis:** `python scripts/docs/check-no-deletions.py`
- **Exit Codes:**
  - `0`: All baseline files intact.
  - `1`: One or more files missing/deleted.
  - `2`: Baseline manifest file not found.

### `scripts/docs/doc-freshness.py`
Verifies that all new Markdown pages have mandatory front matter and are within review cadence.
- **Synopsis:** `python scripts/docs/doc-freshness.py [root_dir]`

### `scripts/docs/check-config-coverage.py`
Scans codebase for environment variables and asserts that all are documented in `docs/reference/configuration.md`.
- **Synopsis:** `python scripts/docs/check-config-coverage.py`
- **Exit Codes:**
  - `0`: All variables documented.
  - `1`: Missing variable documentation detected.

---

## 3. Browser & Integration Test Scripts

### `Approch-1/scripts/browser_verify_complete_suite.py`
Automated headless Playwright Chromium test validating all 9 tabs on `http://127.0.0.1:5173`.
- **Synopsis:** `python Approch-1/scripts/browser_verify_complete_suite.py`
- **Environment Variables:**
  - `CHROME_PATH`: Custom path to Google Chrome binary (default: `C:\Program Files\Google\Chrome\Application\chrome.exe`).
  - `EVIDENCE_DIR`: Directory where PNG screenshots are saved.
- **Exit Codes:**
  - `0`: All 9 tabs visited with zero console errors.
  - `AssertionError (1)`: Console error or uncaught exception detected.

---

## 4. Standalone Microservice Launchers

### `Approach-3-Agentic-AI/run_agentic.py`
Starts the standalone 6-agent forensic microservice.
- **Synopsis:** `python Approach-3-Agentic-AI/run_agentic.py`
- **Environment Variables:**
  - `AGENTIC_HOST`: Bind host (default: `127.0.0.1`).
  - `AGENTIC_PORT`: Bind port (default: `8020`).

### `submission/scripts/serve.py`
FastAPI server hosting the standalone zero-dependency laboratory.
- **Synopsis:** `python submission/scripts/serve.py`
- **Default Port:** `8080`.

**Evidence:** `submission/START_DEMO.ps1`, `Approch-1/scripts/browser_verify_complete_suite.py`, `scripts/docs/check-no-deletions.py`
