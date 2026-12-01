---
title: "How to Run Tests and Verification Suites"
description: "Step-by-step instructions for executing documentation preservation guards, API health probes, unit/integration suites, and the automated Playwright browser test."
quadrant: how-to
audience: [developer, contributor, operator, auditor]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/scripts/browser_verify_complete_suite.py", "scripts/docs/check-no-deletions.py", "scripts/docs/doc-freshness.py"]
---

# How to Run Tests and Verification Suites

Use this guide when preparing commits, validating continuous integration (CI) release gates, or executing end-to-end regression tests before academic evaluation.

---

## 1. Testing Pipeline Architecture (ASCII View)

```
===================================================================================================================
                                      TESTING & QUALITY GATES MESH (ASCII)
===================================================================================================================

  [ TEST SUITE 1: DOCUMENTATION PRESERVATION GUARD ]
  Command: python scripts/docs/check-no-deletions.py
  Asserts: 145/145 baseline files intact (0 deleted, 0 moved, exact sha256 checksums)
  Passing Result: "SUCCESS: All baseline documentation files are preserved."
         │
         ▼
  [ TEST SUITE 2: DOCUMENTATION FRESHNESS & COVERAGE GUARDS ]
  Command: python scripts/docs/doc-freshness.py && python scripts/docs/check-config-coverage.py
  Asserts: Valid Diátaxis front matter on all 80 pages; 0 undocumented environment variables
  Passing Result: "0 problem(s) | 0 undocumented variable(s) of 41 found"
         │
         ▼
  [ TEST SUITE 3: MICROSERVICE API PROBES ]
  Command: curl -s http://127.0.0.1:3000/api/health && curl -s http://127.0.0.1:8000/health
  Asserts: Gateway and ML microservices online and returning valid JSON health envelopes
  Passing Result: {"status":"ok"} | {"status":"healthy"}
         │
         ▼
  [ TEST SUITE 4: END-TO-END PLAYWRIGHT 9-TAB TEST ]
  Command: python Approch-1/scripts/browser_verify_complete_suite.py
  Asserts: Automates Chrome across all 9 views; verifies zero browser console errors
  Passing Result: "PASS: Zero console errors recorded across all 9 tabs!"
===================================================================================================================
```

---

## 2. Testing Framework Mindmap

```mermaid
mindmap
  root((Test Suites))
    ::icon(fa fa-vial-circle-check)
    Documentation Integrity
      check-no-deletions.py (Rule R1: 145 files)
      doc-freshness.py (Diataxis front matter schema)
      check-config-coverage.py (41 env vars)
      gen-llms-txt.py (80 indexed pages)
    Microservice Health
      Node Gateway (:3000) -> /api/health
      FastAPI ML (:8000) -> /health
      FastAPI Agentic (:8020) -> /health
      Approach 1 Hub (:8001) -> /health
    Model Benchmarks & Eval
      evaluation.py (Classical ML metrics)
      train_supervised.py (PyTorch DL metrics)
      run_agentic.py (Approach 3 cohort eval)
    End-to-End E2E Automation
      Playwright in Google Chrome
      Tests all 9 Navigation Tabs
      Asserter: Zero Console Errors
      Screenshot Artifacts Capture
```

---

## 3. Step-by-Step Test Execution

### Step 1: Execute Documentation Preservation Guard

Run this check before any commit to ensure baseline files remain untampered:

```powershell
python scripts/docs/check-no-deletions.py
```

**Expected Console Output:**
```text
Baseline Manifest Check: 145 files tracked.
  - Completely intact (exact sha256): 144
  - Additively enhanced / modified: 1
  - Missing / deleted: 0
SUCCESS: All baseline documentation files are preserved.
```

---

### Step 2: Execute Freshness and Environment Coverage Checks

Assert that all documentation pages comply with Diátaxis metadata standards and that all environment variables are fully documented:

```powershell
python scripts/docs/doc-freshness.py
python scripts/docs/check-config-coverage.py
```

**Expected Console Output:**
```text
0 problem(s)
0 undocumented variable(s) of 41 found
```

---

### Step 3: Run Microservice Health Probes

Ensure your local stack is running (`.\submission\START_DEMO.ps1`), then verify all three API ports:

```powershell
# Probe Node.js Express Gateway
curl -s http://127.0.0.1:3000/api/health

# Probe Python ML Microservice
curl -s http://127.0.0.1:8000/health

# Probe Python Agentic Microservice
curl -s http://127.0.0.1:8020/health
```

**Expected Responses:**
- Gateway: `{"status":"ok"}`
- ML Microservice: `{"status":"healthy"}`
- Agentic Microservice: `{"status":"healthy","service":"agentic-ai-fraud-detection","agents":6}`

---

### Step 4: Run the Complete 9-Tab Playwright Browser Test

Launch the automated end-to-end browser evaluation suite:

```powershell
python Approch-1/scripts/browser_verify_complete_suite.py
```

**Expected Execution Log:**
```text
[Tab 1/9] Navigating to Overview Page (http://127.0.0.1:5173)...
[Tab 2/9] Signing in as student author ganesh...
[Tab 3/9] Testing Platform User Guide & Pipeline Simulator...
[Tab 4/9] Testing Classical ML Tab (Preset: High-Value Inpatient Surgery)...
[Tab 5/9] Testing Deep Learning Tab (TabTransformer evaluation)...
[Tab 6/9] Testing Agentic AI Tab with Agent K (7-Tool Consensus)...
[Tab 7/9] Testing Decision Model Tab (Dual-Mode Adjudication)...
[Tab 8/9] Testing Research & Viva Tab (Document previews)...
[Tab 9/9] Testing Dedicated AI Assistant Chat Tab...
PASS: Zero console errors recorded across all 9 tabs!
ALL 9 TABS FULLY FUNCTIONAL AND VERIFIED.
```

---

## 4. Test Troubleshooting & Remediation

| Test Finding | Root Cause | Exact Remedy |
|---|---|---|
| `LINES REMOVED: documentation/...` | A baseline file was truncated or modified non-additively. | Revert changes using git or restore the original baseline lines. |
| `missing front matter` | A newly authored markdown file lacks Diátaxis front matter. | Add YAML block containing `title`, `description`, `quadrant`, `owner`, `status`, and `last_reviewed`. |
| `UNDOCUMENTED: MY_ENV_VAR` | Code references an env var not present in `docs/reference/configuration.md`. | Add the variable specification table row to `docs/reference/configuration.md`. |
| `Playwright error: Target page closed` | Google Chrome is not installed at the default path. | Install Chrome or set `CHROME_PATH` environment variable. |

**Evidence:** `scripts/docs/check-no-deletions.py`, `scripts/docs/doc-freshness.py`, `scripts/docs/check-config-coverage.py`, `Approch-1/scripts/browser_verify_complete_suite.py`
