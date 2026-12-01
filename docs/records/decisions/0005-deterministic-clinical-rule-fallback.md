---
title: "ADR-0005: Deterministic Clinical Heuristic Fallback for LLM Adjudication"
description: Guarantee zero-downtime offline adjudication by pairing cloud LLM reasoning with an embedded clinical rule engine.
quadrant: record
owner: "@varshith"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["B. Varshith", "J. Ganesh"]
consulted: ["Prof. Ramesh Athe"]
informed: ["Project Examiners"]
---

# 0005. Deterministic Clinical Heuristic Fallback for LLM Adjudication

## Context and Problem Statement

Tier-2 clinical adjudication relies on cloud LLMs (OpenRouter free tier, Google Gemini, Groq) to synthesize medical rationales. However, cloud APIs introduce risks of rate limits (HTTP 429), network latency, quota exhaustion, or internet outages during faculty viva presentations.

## Decision Drivers

* High availability: Adjudication must never fail or return a 500 error due to third-party outages.
* Deterministic auditability: Rules must produce verified, reproducible scores.
* Zero external cost for continuous offline testing.

## Considered Options

* Return HTTP 503 error when cloud LLM fails.
* Retry cloud LLM indefinitely with exponential backoff.
* Embed an offline deterministic Clinical Heuristic Decision Engine with automatic failover.

## Decision Outcome

Chosen option: "Embed deterministic Clinical Heuristic Decision Engine", implemented in `Approch-1/webapp/app.py` and `Approach-3-Agentic-AI/app/api/predict.py`.

### Consequences

* Good, because if OpenRouter or Gemini fails, adjudication completes offline in **0.4 ms** with structured audit findings.
* Good, because viva presentations can proceed smoothly even on air-gapped or offline networks.
* Bad, because heuristic fallbacks produce templated clinical text rather than free-form conversational reasoning.

## More Information

* Evidence: `Approch-1/webapp/app.py`, `Approach-3-Agentic-AI/app/api/predict.py`
