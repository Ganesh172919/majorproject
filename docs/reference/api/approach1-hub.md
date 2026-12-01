---
title: Approach 1 research portal API
description: Health, evaluation, batch triage, and saved-claim routes for the research portal on port 8001.
quadrant: reference
audience: [api-consumer, researcher, developer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-12
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [Approch-1/webapp/app.py, Approch-1/src/auth_and_chat.py, Approch-1/src/database.py]
---

# Approach 1 research portal API

The research portal listens at `http://127.0.0.1:8001` by default. For routes that require sign-in, send the `hf_session` cookie issued by `POST /api/auth/login`. The login JSON body uses `identifier` for a username or email and `password` for the account password. `GET /api/auth/me` reports whether the session is authenticated. [Local portal setup](../../tutorials/run-local-portal-demo.md)

## Health and sample inputs

| Route | Access | Response |
| --- | --- | --- |
| `GET /api/health` | Public | `status` is `online` when six classical checkpoints are loaded and `degraded` otherwise. Inspect `models_loaded`, `preprocessor_ready`, `features_count`, and `database_connected`. |
| `GET /api/claims/samples` | Public | Single-claim scenarios. Use a scenario's `data` object as the intake body for a synthetic evaluation. |
| `GET /api/batch/sample-portfolio` | Public | Up to 20 benchmark rows, including benchmark references and labels. |

## Claim evaluation routes

All routes in this table require sign-in and accept JSON. Use the intake field names from the samples endpoint, such as `ClaimAmount`, `PatientAge`, and `ProviderSpecialty`. Omit `ClaimStatus`, `ClaimID`, `PatientID`, and `ProviderID`.

| Route | Behavior and response |
| --- | --- |
| `POST /api/evaluate` | Runs and saves the four-approach evaluation. Returns `claim_id`, `claim_reference`, `ml_evaluations`, `dl_evaluations`, `agentic_evaluation`, `decision_audit`, and `telemetry`. Set `agent_reasoning` to `local` and `decision_provider` to `heuristic` for a local run. |
| `POST /api/simulate` | Scores an input with the classical models. Returns `consensus_risk`, `verdict`, and `model_scores`. |
| `POST /api/agentic/investigate` | Runs Agent K and returns investigation evidence and stage telemetry. |
| `POST /api/decision/custom` | Runs a Decision Model follow-up. Set `decision_evidence_scope` to `quick` for classical scores and attribution or `investigation` for the full investigation. Set `decision_provider` to `heuristic` for local rules. Returns `decision_audit`, `evidence_scope`, `telemetry`, and `saved_to_claim_id`. |

To attach a follow-up, add the `claim_id` returned by `POST /api/evaluate` and reuse the same intake fields. The server returns `404` for a missing claim, `403` for a benchmark or another account's claim, and `409` when the supplied intake differs from the saved intake. With no `claim_id`, `saved_to_claim_id` is `null`. [Saved-claim walkthrough](../../how-to/ai/review-saved-claim.md)

## Batch triage routes

| Route | Request |
| --- | --- |
| `POST /api/batch/evaluate` | JSON object with a `claims` array of 1 to 1,000 rows. An empty array returns `400`. An invalid row returns `422` with `detail.row` and `detail.errors`. |
| `POST /api/batch/upload-evaluate` | Multipart form with a `file` field containing a `.csv` or `.xlsx` spreadsheet. The upload limit is 10 MB. An oversized file returns `413`. |

Both routes require sign-in and return `summary`, `adjudicated_claims`, `telemetry`, and `requires_human_review`. The batch uses classical checkpoint scores. [Spreadsheet example and score thresholds](../../how-to/ai/run-batch-triage.md)

## Saved claim routes

| Route | Response |
| --- | --- |
| `GET /api/claims/my-history` | Saved evaluations and recent chat answers for the signed-in account. The `limit` query parameter defaults to 50 claim records and accepts 1 to 200. |
| `GET /api/claims/{claim_id}` | Claim record, model evaluations, and latest decision audit. |
| `GET /api/claims/{claim_id}/log` | Latest stored run log, verdict, decision source, and model identifier. |
| `GET /api/claims/{claim_id}/dossier` | PDF attachment. |
| `GET /api/claims/{claim_id}/dossier/preview` | PDF preview metadata. Append `/page/{number}` for a rendered page. |

Submitted claims require the owner's session. The public benchmark records are available by ID. The claim-specific routes return `404` when the claim is missing.

**Evidence**

- Health, evaluation, batch, and claim routes. [Portal API](../../../Approch-1/webapp/app.py)
- Session cookie, account routes, and saved-audit lookup. [Portal authentication](../../../Approch-1/src/auth_and_chat.py), [database queries](../../../Approch-1/src/database.py)
