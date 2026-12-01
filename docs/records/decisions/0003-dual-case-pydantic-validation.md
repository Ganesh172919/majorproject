---
title: "ADR-0003: Adopt Dual-Case Pydantic Normalization in Agentic Service"
description: Enable seamless interoperability across React snake_case and Excel PascalCase inputs via pre-validation normalization.
quadrant: record
owner: "@varshith"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["B. Varshith", "M. Jagadeshwar"]
consulted: ["J. Ganesh"]
informed: ["Project Examiners"]
---

# 0003. Adopt Dual-Case Pydantic Normalization in Agentic Service

## Context and Problem Statement

The Excel claims dataset and Approach 1 feature pipeline use `PascalCase` column headers (`ClaimAmount`, `PatientAge`, `ProviderSpecialty`), whereas standard JavaScript/TypeScript frontend idioms and Node API conventions favor `snake_case` (`claim_amount`, `patient_age`, `provider_specialty`). Interoperability between React and the standalone Agentic microservice caused 422 Unprocessable Entity errors when field casing mismatched.

## Decision Drivers

* Flawless interoperability across both React dashboard and Python batch scripts.
* Zero breaking changes for existing Excel dataset column names.
* Strict schema validation without silent field dropping.

## Considered Options

* Force React dashboard to use `PascalCase`.
* Force all Python code and Excel pipelines to rewrite columns to `snake_case`.
* Implement a pre-validation normalizer (`_normalize_pascal_case_aliases`) in Pydantic.

## Decision Outcome

Chosen option: "Dual-case Pydantic normalization", implemented via a `@model_validator(mode="before")` on `ClaimInput` in `Approach-3-Agentic-AI/app/api/predict.py`. It dynamically maps PascalCase keys to canonical snake_case attributes before field validation.

### Consequences

* Good, because both `{"claim_amount": 100}` and `{"ClaimAmount": 100}` pass validation seamlessly.
* Good, because scalar diagnosis/procedure codes are automatically wrapped in lists if submitted as single strings.
* Bad, because pre-validation normalization introduces a minor (~0.01 ms) dictionary remapping overhead.

## More Information

* Evidence: `Approach-3-Agentic-AI/app/api/predict.py` (lines 25-56)
