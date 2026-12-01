# Agentic Dashboard Pages & Intake Forms (`frontend/src/agentic/pages/`)

## 1. Directory Overview

Contains the primary page sections and claim evaluation form driving the Approach 3 Agentic Console within `frontend/`.

---

## 2. File-by-File Technical Reference

- [`AgenticDashboard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/AgenticDashboard.tsx) (142 lines): Composes Section 01 (`Six specialists. One clear verdict.` rendering `AGENTS` cards) and Section 02 (`Claim analysis` housing `ClaimInputForm` alongside the `How the review works` 3-step flowchart aside).
- [`ClaimInputForm.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/ClaimInputForm.tsx) (260 lines): Controlled claim submission form accepting financial, demographic, clinical specialty, cluster, submission channel, ICD-10 diagnosis codes, and procedure codes (`splitCodes`). Invokes `predictClaim()` (`POST /agentic/predict`), derives triage recommendations (`getRecommendation()`), displays `ScoreGauge` + `AuditTrail`, and supports JSON report export.
