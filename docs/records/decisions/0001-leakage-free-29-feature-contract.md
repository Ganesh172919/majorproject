---
title: "ADR-0001: Adopt Leakage-Free 29-Feature Contract and Exclude Post-Adjudication Status"
description: Eliminate target leakage by strictly excluding ClaimStatus and patient/provider identifiers from model inputs.
quadrant: record
owner: "@ganesh"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["J. Ganesh", "M. Jagadeshwar"]
consulted: ["Prof. Ramesh Athe"]
informed: ["Project Examiners"]
---

# 0001. Adopt Leakage-Free 29-Feature Contract and Exclude Post-Adjudication Status

## Context and Problem Statement

The raw dataset `Health Insurance Fraud Claims.xlsx` contains 19 columns, including `ClaimStatus` (`Approved`, `Denied`, `Pending`) and surrogate IDs (`ClaimID`, `PatientID`, `ProviderID`). In historical data, `Denied` claims strongly correlate with fraud. Including `ClaimStatus` in training features causes catastrophic target leakage, inflating test accuracy to an artificial 100% while rendering the model useless for pre-adjudication intake.

## Decision Drivers

* Scientific validity and avoidance of post-adjudication data contamination.
* Generalization to new, unadjudicated claims in production.
* Prevention of tree models memorizing unique surrogate ID keys.

## Considered Options

* Include all 19 columns verbatim.
* Drop IDs but retain `ClaimStatus`.
* Establish strict 29-feature contract excluding `ClaimStatus`, `ClaimID`, `PatientID`, and `ProviderID`.

## Decision Outcome

Chosen option: "Establish strict 29-feature contract", because it guarantees zero target leakage. All models must evaluate only intake information available at filing time.

### Consequences

* Good, because test performance reflects true prospective generalization ($F_1 = 0.9877$ for XGBoost).
* Good, because Pydantic schemas enforce this boundary at API ingestion.
* Bad, because raw high-cardinality diagnosis and procedure strings must be evaluated separately in Agent K rather than dense tabular matrices.

## More Information

* Evidence: `Approch-1/src/features.py`, `ml-service/app/schemas/claims.py`
