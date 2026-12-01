---
title: "ADR-0007: Cascading Multi-Provider LLM Strategy with Local Heuristic Fallback"
description: "Architectural decision on cascading multi-provider LLM failover and deterministic local heuristic fallback."
quadrant: record
owner: "@jagadeshwar"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["J. Ganesh", "M. Jagadeshwar", "B. Varshith"]
consulted: ["Prof. Ramesh Athe"]
informed: ["IIIT Dharwad Mini-Project 2 Evaluation Board"]
---

# ADR-0007: Cascading Multi-Provider LLM Strategy with Local Heuristic Fallback

## Context and problem statement

The Approach 1 `ClaimDecisionModel` requires a natural-language adjudication narrative to accompany
each fraud-triage decision for evaluators and human reviewers. During an academic demo, cloud LLM
access is unreliable: free tiers impose rate limits (HTTP 429), individual credentials can be
rejected (HTTP 401/403), and an offline evaluation environment must still produce a usable verdict.
Locking in to a single LLM vendor would create a single point of failure and risk a stalled
demonstration.

## Decision drivers

* **Free-tier cost during academic demo** — no budget for paid inference; only `:free`-suffixed
  OpenRouter slugs or free-tier Gemini / Groq / Fireworks keys are used unless `OPENROUTER_ALLOW_PAID=true`.
* **Rate-limit resilience** — HTTP 429 responses include a `Retry-After` header; the system trips a
  per-provider cooldown circuit-breaker (`DEFAULT_COOLDOWN_SECONDS = 180`) and advances to the next
  provider rather than blocking.
* **Zero-downtime fallback** — every provider failure (network timeout, schema validation error,
  budget exhaustion) falls back to the deterministic `_clinical_heuristic_adjudication` engine so a
  demonstration never stops.
* **GDPR offline capability** — the heuristic engine requires no network connection and transmits no
  patient data to external services, satisfying an offline evaluation environment.
* **Multi-key credential rotation** — up to `DECISION_MAX_KEYS_PER_PROVIDER` (default 3) keys per
  provider are rotated on HTTP 401/403 before advancing to the next provider.

## Considered options

* **Single-provider (OpenRouter only)** — simple, but a rate limit or outage stops all LLM
  adjudication for the entire demo session.
* **Single-provider (Gemini only)** — Google free tier is generous but quota-limited per minute;
  no cross-provider resilience.
* **Cascading multi-provider with local heuristic fallback** — chosen option; routes through
  OpenRouter → Groq → Gemini → Fireworks in `auto` mode, with the deterministic heuristic as
  the guaranteed last resort.
* **On-device open-source model (e.g. Llama via Ollama)** — would require GPU hardware not
  available in the demo environment and slow inference unsuitable for interactive evaluation.

## Decision outcome

Chosen option: **"Cascading multi-provider with local heuristic fallback"**, because it eliminates
every single point of failure while remaining entirely free-tier compatible and fully offline
capable via the deterministic engine.

The cascade order in `auto` mode is `REMOTE_PROVIDERS = ("openrouter", "groq", "gemini", "fireworks")`.
When `preferred_provider="openrouter"` the failover chain is `OPENROUTER_FAILOVER = ("openrouter", "groq", "gemini")`.
Investigation-packet synthesis uses `("gemini", "groq")` for Agent K.

Provider configuration is driven exclusively by environment variables:

| Provider   | Primary env var        | Model env var        | Default model                              |
|------------|------------------------|----------------------|--------------------------------------------|
| OpenRouter | `OPENROUTER_API_KEY`   | `OPENROUTER_MODEL`   | `openrouter/free`                          |
| Groq       | `GROQ_API_KEY`         | `GROQ_MODEL`         | `qwen/qwen3.8-27b`                         |
| Gemini     | `GEMINI_API_KEY`       | `GEMINI_MODEL`       | `gemini-3.5-flash-lite`                    |
| Fireworks  | `FIREWORKS_API_KEY`    | `FIREWORKS_MODEL`    | `accounts/fireworks/models/gpt-oss-120b`   |

Key-pool env vars (`OPENROUTER_KEY_POOL`, `GROQ_KEY_POOL`, …) allow comma-separated credential
lists for high-rotation environments.

Timing is bounded by `DECISION_REQUEST_TIMEOUT_SECONDS` (default 25 s per socket) and
`DECISION_TOTAL_BUDGET_SECONDS` (default 45 s across all remote attempts) to guarantee
interactive latency.

### Consequences

* Good, because a demo cannot stall: the heuristic engine always produces a verdict using the
  six Approach 1 model scores and six clinical screening rules.
* Good, because zero paid API calls are made unless `OPENROUTER_ALLOW_PAID=true` is explicitly set.
* Good, because `<think>…</think>` reasoning blocks from chain-of-thought models are stripped
  before JSON schema validation, ensuring compatibility with reasoning LLMs on OpenRouter Free.
* Good, because provider cooldown state is per-instance (`_openrouter_cooldown_until`, etc.),
  so a rate-limited provider is automatically retried after `Retry-After` seconds.
* Bad, because the heuristic fallback confidence score (`policy_support_not_calibrated`) is a
  normalized rule-trigger count, not a calibrated probability — evaluators must interpret it
  as policy support, not empirical accuracy.
* Bad, because maintaining four provider configurations adds operational surface area; each
  provider's model catalogue changes independently (e.g. `gemini-2.0-flash` was delisted on
  11 Nov 2026 and replaced by `gemini-3.5-flash-lite`).

### Confirmation

Validated in `Approch-1/src/decision_model.py`:
- `REMOTE_PROVIDERS`, `OPENROUTER_FAILOVER`, `DEFAULT_COOLDOWN_SECONDS` constants define the cascade.
- `ClaimDecisionModel.evaluate_claim()` implements the routing loop with cooldown circuit-breakers.
- `ClaimDecisionModel._clinical_heuristic_adjudication()` is the guaranteed offline fallback.
- `Approch-1/src/config.py` lines 97–144 declare all provider env vars and default models.
- The browser automation suite (`Approch-1/scripts/browser_verify_complete_suite.py`) exercises
  the heuristic path explicitly to confirm zero-network resilience.

## More information

**Evidence:** `Approch-1/src/config.py`, `Approch-1/src/decision_model.py`
