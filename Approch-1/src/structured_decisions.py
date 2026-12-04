"""Bounded evidence and typed responses for the two OpenRouter Decisions models."""

import json
import re
import time

import requests
from .provider_runtime import provider_post, accept_response, LANGUAGE

from .config import DECISION_MAX_KEYS_PER_PROVIDER

DECISION_MODELS = {
    "respan/span-01-lite:free": "Respan Span-01 Lite",
    "parallel/decisions-fast:free": "Parallel Decisions Fast",
}
RESPAN_MODEL = "respan/span-01-lite:free"

DECISION_QUESTIONS = {
    "screening": "Do these screening signals support additional human review? Use only the supplied signals. "
                 "Consider agreement across models and the number of flags. Review does not establish fraud.",
    "disagreement": "Do the supplied model signals disagree enough to merit a closer comparison?",
    "missing_evidence": "Are the supplied model signals too limited to interpret the screening outcome confidently?",
}
REVIEW_THRESHOLD = 0.80
DECISIONS_BUDGET_SECONDS = 10.0
ATTEMPT_TIMEOUT_SECONDS = 4.5
ENDPOINT = "alpha/decisions"
OPTIONAL_SIGNALS = ("intake_tree_risk_pct", "supervised_dl_risk_pct", "agentic_risk_pct", "rule_hits")


def valid_probability(value):
    return type(value) in (int, float) and 0 <= value <= 1


def decision_evidence(local, ml_results, extra_evidence):
    scores = [row["probability"] for row in ml_results.values()
              if isinstance(row, dict) and valid_probability(row.get("probability"))]
    optional = extra_evidence or {}
    signals = {
        key: round(optional[key], 1) for key in OPTIONAL_SIGNALS
        if type(optional.get(key)) in (int, float) and 0 <= optional[key] <= 100
    }
    return {
        "context": "Insurance fraud-screening evidence for human review",
        "checkpoints_measured": len(scores),
        "checkpoints_above_screening_cutoff": sum(score >= 0.5 for score in scores),
        "mean_checkpoint_score": round(local["consensus_ml_risk"], 2) if scores else None,
        "screening_rule_count": len(local["flagged_indicators"]),
        **signals,
    }


def read_answer(payload, requested_model):
    """Accept only a typed answer from the requested model family."""
    actual = payload.get("model")
    root = re.escape(requested_model.removesuffix(":free"))
    if not isinstance(actual, str) or not re.fullmatch(root + r"(?:-\d{8})?(?::free)?", actual):
        raise ValueError("unexpected response model")
    answer = (payload.get("answers") or {}).get("review_signal") or {}
    value = answer.get("noul")
    if answer.get("type") != "noul" or not valid_probability(value):
        raise ValueError("invalid or refused typed answer")
    return actual, round(float(value), 6)


def request_decision(base_url, keys, model, state, focus, deadline, retry_after_seconds):
    if model not in DECISION_MODELS:
        raise ValueError('Only the fixed free Decisions allowlist is permitted')
    url = f"{base_url.rstrip('/').removesuffix('/v1').removesuffix('/alpha')}/{ENDPOINT}"
    payload = {
        "model": model,
        "provider": {"max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0}},
        # Respan accepts plain text or a conversation span. A JSON string keeps
        # the same aggregate evidence without adding a fabricated conversation.
        "state": json.dumps(state, separators=(",", ":"), allow_nan=False) if model == RESPAN_MODEL else state,
        "questions": {"review_signal": {"type": "noul", "instructions": DECISION_QUESTIONS[focus] + f" Respond in {LANGUAGE.get()}."}},
    }
    attempts = []
    for index, key in enumerate(keys[:DECISION_MAX_KEYS_PER_PROVIDER]):
        remaining = deadline - time.perf_counter()
        if remaining < 0.1:
            break
        started = time.perf_counter()
        attempt = {"provider": "openrouter", "requested_model": model, "key_index": index,
                   "endpoint": ENDPOINT, "status": "failed"}
        attempts.append(attempt)
        try:
            response = provider_post(url, json=payload, timeout=min(remaining, ATTEMPT_TIMEOUT_SECONDS),
                                     headers={"Authorization": f"Bearer {key}"}, allow_redirects=False)
            status = response.status_code
            attempt["http_status"] = status
            if status == 200 and time.perf_counter() <= deadline:
                content = response.json()
                actual, probability = read_answer(content, model)
                cost = (content.get('usage') or {}).get('cost')
                if cost is not None and (not valid_probability(cost) or cost != 0):
                    raise ValueError('Nonzero or invalid reported usage cost')
                accept_response(response)
                attempt.update(status='cached' if getattr(response,'hf_cache_hit',False) else 'valid', actual_model=actual,
                               zero_price_ceiling=True, reported_cost=cost)
                return probability, attempts
            reason = {400: "request rejected", 401: "authentication rejected", 403: "access rejected",
                      404: "model not found", 429: "rate limited"}.get(status, f"HTTP {status}")
            attempt["failure_reason"] = getattr(response,'hf_local_reason',None) or ("reply exceeded scheduling budget" if status == 200 else reason)
            if getattr(response,'hf_local_reason',None):
                attempt['network_request_made'] = False
            if status == 429:
                attempt["retry_after_seconds"] = retry_after_seconds(response.headers.get("Retry-After"))
        except requests.Timeout:
            attempt["failure_reason"] = "network timeout"
        except requests.RequestException:
            attempt["failure_reason"] = "network request failed"
        except (ValueError, AttributeError, TypeError):
            attempt["failure_reason"] = "invalid or refused Decisions answer"
        finally:
            attempt["latency_ms"] = round((time.perf_counter() - started) * 1000, 3)
        if attempt.get("http_status") not in (401, 403):
            break
    return None, attempts
