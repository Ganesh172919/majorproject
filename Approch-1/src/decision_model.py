"""Auditable local claim triage with typed Decisions evidence and separate Agent K narration."""

from typing import Any, Dict, List, Optional
from email.utils import parsedate_to_datetime
import json
import math
import re
import time
import requests
from .provider_runtime import provider_post, accept_response, LANGUAGE, cloud_allowed
from .money import format_model_money
from .runtime_state import cooldown_remaining
from urllib.parse import urlsplit

from .config import (
    OPENROUTER_API_KEY, OPENROUTER_KEY_POOL, OPENROUTER_BASE_URL,
    GROQ_KEY_POOL, GROQ_MODEL, GROQ_BASE_URL, GEMINI_KEY_POOL, GEMINI_BASE_URL,
    DECISION_REQUEST_TIMEOUT_SECONDS, DECISION_TOTAL_BUDGET_SECONDS,
    DECISION_MAX_KEYS_PER_PROVIDER,
)
from .logger import get_decision_logger
from .structured_decisions import (
    DECISION_MODELS, DECISION_QUESTIONS, DECISIONS_BUDGET_SECONDS, ENDPOINT, REVIEW_THRESHOLD,
    decision_evidence, request_decision, valid_probability,
)

logger = get_decision_logger("approach1.decision")
DEFAULT_COOLDOWN_SECONDS = 180
AGENT_K_GEMINI_MODEL = "gemini-3.5-flash-lite"
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def validate_model_override(provider: str, model: Optional[str]) -> Optional[str]:
    """Enforce the Decision Model allowlist independently of the browser."""
    if provider not in {"auto", "openrouter", "heuristic"}:
        return "Choose OpenRouter Decisions or local review rules."
    if model is not None and (provider == "heuristic" or model not in DECISION_MODELS):
        return "Choose Respan Span-01 Lite or Parallel Decisions Fast."
    return None


def build_review_handoff(decision: Dict[str, Any], investigation: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Carry the more urgent review recommendation into the reviewer handoff."""
    decision_route = {
        "APPROVED": "ROUTINE_REVIEW",
        "FLAGGED_FOR_INVESTIGATION": "MANUAL_REVIEW",
        "ESCALATED_TO_SIU": "ESCALATE_TO_SIU",
    }.get(decision["verdict"], "MANUAL_REVIEW")
    agent_route = investigation["review_route"] if investigation else None
    severity = ("ROUTINE_REVIEW", "MANUAL_REVIEW", "ESCALATE_TO_SIU")
    route = max((decision_route, agent_route or decision_route), key=severity.index)
    if agent_route is None:
        reason = "Decision support supplied the review route for this evidence scope."
    elif agent_route == decision_route:
        reason = "Agent K and Decision support recommended the same review route."
    elif route == agent_route:
        reason = "Agent K recommended a higher level of review. The handoff retains that referral."
    else:
        reason = "Decision support recommended a higher level of review. The handoff retains that referral."
    return {"route": route, "reason": reason, "agent_route": agent_route, "decision_route": decision_route,
            "checks": investigation["review_checks"] if investigation else []}


class ClaimDecisionModel:
    """Combine measured predictions with local rules and typed model evidence."""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.openrouter_keys = list(OPENROUTER_KEY_POOL)
        if api_key and api_key.strip():
            self.openrouter_keys = [api_key.strip()] + [
                k for k in self.openrouter_keys if k != api_key.strip()]
        if not self.openrouter_keys and OPENROUTER_API_KEY:
            self.openrouter_keys = [OPENROUTER_API_KEY]
        self.openrouter_base_url = base_url or OPENROUTER_BASE_URL
        self.groq_keys = list(GROQ_KEY_POOL)
        self.groq_model = GROQ_MODEL
        self.groq_base_url = GROQ_BASE_URL
        self.gemini_keys = list(GEMINI_KEY_POOL)
        self.gemini_base_url = GEMINI_BASE_URL

    def configured_providers(self) -> Dict[str, Dict[str, Any]]:
        return {"openrouter": {
            "label": "OpenRouter Decisions", "configured": bool(self.openrouter_keys),
            "key_count": len(self.openrouter_keys), "default_model": next(iter(DECISION_MODELS)),
            "cooling_down": bool(self.openrouter_keys) and all(cooldown_remaining(f'{urlsplit(self.openrouter_base_url).netloc}/{model}') > 0 for model in DECISION_MODELS),
        }}

    def evaluate_claim(self, claim_data: Dict[str, Any], ml_results: Dict[str, Any],
                       xai_explanation: Optional[Dict[str, Any]] = None,
                       force_heuristic: bool = False, preferred_provider: str = "auto",
                       model_override: Optional[str] = None, temperature: Optional[float] = None,
                       reviewer_note: Optional[str] = None, extra_evidence: Optional[Dict[str, Any]] = None,
                       decision_focus: str = "screening", allow_backup: bool = False) -> Dict[str, Any]:
        """Keep the rules available offline and use the cloud signal to request review."""
        started = time.perf_counter()
        deadline = started + DECISIONS_BUDGET_SECONDS
        provider = "heuristic" if force_heuristic else preferred_provider or "auto"
        local = self._clinical_heuristic_adjudication(claim_data, ml_results, xai_explanation)
        focus = decision_focus if decision_focus in DECISION_QUESTIONS else "screening"
        result = {**local, "decision_source": "local_policy", "requested_provider": provider,
                  "provider_attempts": [], "custom_model_requested": model_override, "decision_focus": focus}
        problem = validate_model_override(provider, model_override)
        reasons = []
        if provider != 'heuristic' and not cloud_allowed():
            reasons.append('Optional cloud-summary consent is absent or withdrawn; local review policy selected')
        elif problem:
            reasons.append(problem)
        elif provider != "heuristic":
            state = decision_evidence(local, ml_results, extra_evidence)
            models = tuple(DECISION_MODELS)
            if model_override:
                backups = tuple(model for model in models if model != model_override) if allow_backup else ()
                models = (model_override, *backups)
                result["backup_model_requested"] = next(iter(backups), None)
            for model in models:
                if not self.openrouter_keys:
                    reasons.append("OpenRouter: no configured API key")
                    break
                cooldown = cooldown_remaining(f'{urlsplit(self.openrouter_base_url).netloc}/{model}')
                if cooldown > 0:
                    reason = f"cooldown ({math.ceil(cooldown)} s remaining)"
                    result["provider_attempts"].append({
                        "provider": "openrouter", "requested_model": model, "endpoint": ENDPOINT,
                        "status": "skipped", "failure_reason": reason, "latency_ms": 0,
                    })
                    reasons.append(f"{DECISION_MODELS[model]}: {reason}")
                    continue
                keys = self.openrouter_keys
                probability, attempts = request_decision(self.openrouter_base_url, keys, model,
                                                          state, focus, deadline, self._retry_after_seconds)
                result["provider_attempts"].extend(attempts)
                if probability is not None:
                    last = attempts[-1]
                    if last["key_index"]:
                        key = keys[last["key_index"]]
                        self.openrouter_keys = [key, *(item for item in self.openrouter_keys if item != key)]
                    self._apply_decision_signal(result, model, last["actual_model"], probability, focus)
                    if last.get('status') == 'cached':
                        result['decision_source'] = 'cached_decisions'
                    break
                last = attempts[-1] if attempts else {}
                reason = last.get("failure_reason", "remote scheduling budget exhausted")
                reasons.append(f"{DECISION_MODELS[model]}: {reason}")
        if reasons:
            result["provider_fallback_reason"] = "; ".join(reasons)
        result['decision_trace'] = {
            'schema_version': 'decision-trace-v1', 'local_verdict': local['verdict'],
            'final_verdict': result['verdict'], 'requires_human_review': True,
            'policy': local['policy_trace'],
            'typed_signal': None if 'decision_probability' not in result else {
                'focus': focus, 'value': result['decision_probability'], 'review_cutoff': REVIEW_THRESHOLD,
                'requested_model': model_override, 'actual_model': result['model_used'],
                'can_add_referral': focus == 'screening',
                'changed_route': result['verdict'] != local['verdict'],
                'meaning': 'Typed answer to the supplied question; not calibrated fraud probability or feature attribution.',
            },
            'source': result['decision_source'],
            'limits': ['Study rules and baseline model associations are not verified insurance policy.',
                       'Supporting intake TreeSHAP explains its XGBoost checkpoint, not the remote Decisions model.',
                       'No internal chain of thought is available or inferred from a typed probability.'],
        }
        result["latency_seconds"] = round(time.perf_counter() - started, 4)
        logger.info("Decision completed: source=%s model=%s remote_attempts=%s", result["decision_source"],
                    result["model_used"], len(result["provider_attempts"]))
        return result

    @staticmethod
    def _apply_decision_signal(result, model, actual_model, probability, focus):
        local_verdict = result["verdict"]
        raises_review = focus == "screening" and probability >= REVIEW_THRESHOLD and local_verdict == "APPROVED"
        verdict = "FLAGGED_FOR_INVESTIGATION" if raises_review else local_verdict
        result.update(provider="openrouter", engine=f"OpenRouter Decisions · {DECISION_MODELS[model]}",
                      model_used=actual_model, decision_source="live_decisions", verdict=verdict,
                      adjudication_decision=verdict, local_verdict=local_verdict,
                      decision_probability=probability, confidence_score=probability,
                      confidence_kind="typed_answer_not_calibrated_for_claims")
        result["clinical_reasoning"] += (
            f" The selected model returned {probability:.1%} for the structured review question. "
            + ("The result added a manual review referral." if raises_review else "The local review route was retained.")
        )

    def _run_agent_synthesis(self, packet):
        if not cloud_allowed():
            return {'model_used': 'Agent K local synthesis', 'decision_source': 'local_policy', 'provider_attempts': [],
                    'provider_fallback_reason': 'Optional cloud-summary consent is absent or withdrawn; local synthesis selected', 'latency_seconds': 0}
        started = time.perf_counter()
        deadline = started + DECISION_TOTAL_BUDGET_SECONDS
        attempts, reasons = [], []
        for name in ("gemini", "groq"):
            keys = getattr(self, f"{name}_keys")
            if not keys:
                reasons.append(f"{name}: no configured API key")
                continue
            result = self._call_agent_provider(name, packet, deadline)
            rows = result.pop("provider_attempts")
            attempts.extend(rows)
            if result.get("success"):
                result.update(decision_source='cached_llm' if result.get('cache_hit') else 'live_llm', provider_attempts=attempts,
                              latency_seconds=round(time.perf_counter() - started, 4))
                if reasons:
                    result["provider_fallback_reason"] = "; ".join(reasons)
                return result
            reason = result["failure_reason"]
            reasons.append(f"{name}: {reason}")
        return {"model_used": "Agent K local synthesis", "decision_source": "local_policy",
                "provider_attempts": attempts, "provider_fallback_reason": "; ".join(reasons),
                "latency_seconds": round(time.perf_counter() - started, 4)}

    def _call_agent_provider(self, name, investigation_packet, deadline):
        keys = getattr(self, f"{name}_keys")
        native_gemini = name == "gemini"
        chosen = AGENT_K_GEMINI_MODEL if native_gemini else self.groq_model
        payload = {
            "model": chosen, "temperature": 0.1, "max_tokens": 2400,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Summarize measured insurance review evidence for a human. "
                 "Use the supplied review route as fixed. Do not invent claims, diagnoses, policy violations or proof of fraud. "
                 f"Return JSON with evidence_summary (string), uncertainties and review_actions (1 to 3 strings each). Respond in {LANGUAGE.get()}; any monetary amounts are Indian rupees (INR)."},
                {"role": "user", "content": json.dumps(investigation_packet, allow_nan=False)},
            ],
        }
        attempts: List[Dict[str, Any]] = []
        reason = "remote scheduling budget exhausted"
        for key_index, key in enumerate(keys[:DECISION_MAX_KEYS_PER_PROVIDER]):
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                reason = "remote scheduling budget exhausted"
                break
            started = time.perf_counter()
            attempt: Dict[str, Any] = {"provider": name, "requested_model": chosen, "key_index": key_index,
                                       "status": "started", 'endpoint': 'generateContent' if native_gemini else 'chat/completions'}
            rotate = False
            try:
                timeout = max(0.1, min(DECISION_REQUEST_TIMEOUT_SECONDS, remaining))
                response = self._post_gemini(chosen, key, payload, timeout, investigation_packet) if native_gemini else provider_post(
                    f"{getattr(self, f'{name}_base_url').rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json=payload, timeout=timeout, allow_redirects=False,
                )
                attempt["http_status"] = response.status_code
                if response.status_code != 200:
                    reason = getattr(response,'hf_local_reason',None) or {429: "rate limited", 401: "authentication rejected", 403: "access rejected",
                              404: "model not found", 400: "request rejected"}.get(
                        response.status_code, f"HTTP {response.status_code}")
                    rotate = response.status_code in (401, 403)
                    if response.status_code == 429:
                        attempt["retry_after_seconds"] = self._retry_after_seconds(response.headers.get("Retry-After"))
                elif time.perf_counter() > deadline:
                    reason = "reply exceeded remote scheduling budget"
                else:
                    data = response.json()
                    if native_gemini:
                        data = self._gemini_response_envelope(data)
                    if isinstance(data, dict) and isinstance(data.get("model"), str):
                        attempt["actual_model"] = data["model"]
                    parsed = self._extract_investigation_summary(data)
                    if parsed is not None:
                        actual_model = data.get("model") if isinstance(data.get("model"), str) else chosen
                        usage = data.get("usage") or {}
                        tokens = usage.get("total_tokens", 0) if isinstance(usage, dict) else 0
                        accept_response(response)
                        attempt.update(status='cached' if getattr(response,'hf_cache_hit',False) else 'valid', actual_model=actual_model,
                                       latency_ms=round((time.perf_counter() - started) * 1000, 3))
                        attempts.append(attempt)
                        if key_index and all(item.get('http_status') in (401, 403) for item in attempts[:-1]):
                            # Reuse the working credential on the next request.
                            setattr(self, f"{name}_keys", [key, *(item for item in keys if item != key)])
                        parsed.update(success=True, engine=f"{name.capitalize()} LLM ({actual_model})",
                                      provider=name, model_used=actual_model, tokens_used=tokens, cache_hit=getattr(response,'hf_cache_hit',False),
                                      provider_attempts=attempts)
                        return parsed
                    reason = "invalid or incomplete decision schema"
            except requests.Timeout:
                reason = "network timeout"
            except requests.RequestException:
                reason = "network request failed"
            except (ValueError, TypeError, AttributeError):
                reason = "invalid provider response"
            attempt.update(status="failed", failure_reason=reason,
                           latency_ms=round((time.perf_counter() - started) * 1000, 3))
            attempts.append(attempt)
            logger.warning("Decision provider %s failed (key #%d): %s", name, key_index, reason)
            if not rotate:
                break
        return {"success": False, "failure_reason": reason, "provider_attempts": attempts}

    def _post_gemini(self, model, key, payload, timeout, investigation_packet):
        """Request native Gemini JSON mode and validate its shape locally."""
        base = self.gemini_base_url.rstrip('/').removesuffix('/openai')
        system, user = (message['content'] for message in payload['messages'])
        request = {
            'systemInstruction': {'parts': [{'text': system}]},
            'contents': [{'role': 'user', 'parts': [{'text': user}]}],
            'generationConfig': {'responseMimeType': 'application/json', 'maxOutputTokens': payload['max_tokens'],
                                 'temperature': payload['temperature']},
        }
        if investigation_packet is not None:
            packet = investigation_packet
            route = packet['review_route'].replace('_', ' ').lower()
            request['contents'][0]['parts'][0]['text'] = (
                f'Review route: {route}. {packet["risk_votes"]} of {packet["signals_measured"]} measured '
                f'signals flagged risk. {packet["rule_hits"]} rules triggered and '
                f'{len(packet["signals_missing"])} signals were missing. Use one concise statement per array.'
            )
            request['generationConfig']['maxOutputTokens'] = 1200
        return provider_post(f'{base}/models/{model}:generateContent',
                             headers={'x-goog-api-key': key}, timeout=timeout, allow_redirects=False,
                             json=request)

    @staticmethod
    def _gemini_response_envelope(data):
        try:
            parts = data['candidates'][0]['content']['parts']
            text = ''.join(part['text'] for part in parts if not part.get('thought') and isinstance(part.get('text'), str))
        except (KeyError, IndexError, TypeError, AttributeError):
            text = ''
        return {'model': data.get('modelVersion'), 'choices': [{'message': {'content': text}}],
                'usage': {'total_tokens': (data.get('usageMetadata') or {}).get('totalTokenCount', 0)}}

    def synthesize_investigation(self, investigation: Dict[str, Any]) -> Dict[str, Any]:
        """Run bounded Gemini/Groq narration while retaining the measured review route."""
        route = investigation['review_route']
        comparison = investigation['model_comparison']
        packet = {'review_route': route, 'agent_risk_pct': investigation['agentic_risk_pct'],
                  'risk_votes': comparison['fraud_votes_count'], 'signals_measured': comparison['total_signals'],
                  'signals_missing': comparison['missing_signals'],
                  'rule_hits': investigation['policy_rules']['triggered_count']}
        result = self._run_agent_synthesis(packet)
        if result['decision_source'] == 'local_policy':
            result.update(evidence_summary=investigation['review_reason'],
                          uncertainties=['The score describes measured study signals and needs human review.'],
                          review_actions=['Check the policy flags and verify the original claim evidence.'])
        return {**result, 'review_route': route}

    def _extract_investigation_summary(self, response: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            content = response['choices'][0]['message']['content']
            if not isinstance(content, str) or len(content) > 10000:
                return None
            summary = json.loads(self._json_candidate(content) or '{}')
            if not isinstance(summary, dict) or not isinstance(summary.get('evidence_summary'), str):
                return None
            if not 1 <= len(summary['evidence_summary'].strip()) <= 2000:
                return None
            for key in ('uncertainties', 'review_actions'):
                items = summary.get(key)
                if not isinstance(items, list) or not 1 <= len(items) <= 3:
                    return None
                if any(not isinstance(item, str) or not 1 <= len(item.strip()) <= 500 for item in items):
                    return None
            return {key: summary[key] for key in ('evidence_summary', 'uncertainties', 'review_actions')}
        except (KeyError, IndexError, TypeError, ValueError):
            return None

    @staticmethod
    def _retry_after_seconds(value: Optional[str]) -> int:
        if isinstance(value, str):
            try:
                if value.isascii() and value.isdecimal() and len(value) <= 10:
                    return max(1, int(value))
                return max(1, math.ceil(parsedate_to_datetime(value).timestamp() - time.time()))
            except (ValueError, TypeError, OverflowError, OSError):
                pass
        return DEFAULT_COOLDOWN_SECONDS

    @staticmethod
    def _json_candidate(content: str) -> Optional[str]:
        """Isolate the JSON object from fences, <think> blocks or a short preamble."""
        text = _THINK_BLOCK.sub("", content).strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text).strip()
        if text.startswith("{"):
            return text
        first, last = text.find("{"), text.rfind("}")
        return text[first:last + 1] if 0 <= first < last else None

    def _clinical_heuristic_adjudication(self, claim_data, ml_results, xai_explanation):
        """Deterministic Clinical Heuristic Fallback Engine (Zero-Network Policy).
        
        Guarantees resilient, 100% offline adjudication failover when cloud LLMs (OpenRouter,
        Groq, Gemini, Fireworks) experience rate limiting (HTTP 429), authentication rejection (HTTP 401/403),
        schema validation failures, or socket timeouts.
        
        Pedagogical Adjudication Rules & Evaluation Logic:
        -------------------------------------------------
        1. Model Risk Consensus:
           Calculates the uncalibrated mean probability across all available Approach 1
           classifiers: avg_risk = (1/M) * sum_{m=1}^M P_m(Fraud | x).
           Triggers indicator if avg_risk >= 0.70.
        2. Billing Segment Cluster Artifact:
           Flags Cluster == 1 (historical empirical billing cluster exhibiting 24.27% fraud rate).
        3. Extreme Billing Outlier:
           Flags ClaimAmount > 15,000 dataset currency units (upper-tail billing outlier).
        4. Economic Multiplier Disproportion:
           Flags ClaimAmount / PatientIncome > 0.40 (invoicing over 40% of subscriber annual income).
        5. Inverted Emergency Billing:
           Flags ClaimType == 'Emergency' and ClaimAmount < 200 (possible fragmented billing).
        6. Geriatric High-Cost Routine Outlier:
           Flags PatientAge > 80, ClaimType == 'Routine', and ClaimAmount > 8,000.
        
        Verdict Resolution Hierarchy:
          - ESCALATED_TO_SIU: If avg_risk >= 0.80 or >= 3 heuristic screening flags trigger.
          - FLAGGED_FOR_INVESTIGATION: If avg_risk >= 0.45, any flag triggers, or no model scores provided.
          - APPROVED: Routine clearance only when avg_risk < 0.45 and zero heuristic flags trigger.
        
        Confidence Score:
          Reports normalized policy support score = min(len(flags), 6) / 6.0, explicitly
          distinguished from calibrated statistical probabilities.
        """
        amount = float(claim_data.get("ClaimAmount", 0.0))
        income = float(claim_data.get("PatientIncome", 0.0))
        age = int(claim_data.get("PatientAge", 40))
        claim_type = str(claim_data.get("ClaimType", "Routine"))
        cluster = int(claim_data.get("Cluster", 0))
        scores = []
        for model in ml_results.values():
            if isinstance(model, dict):
                value = model.get("probability")
                if valid_probability(value):
                    scores.append(float(value))
        avg_risk = sum(scores) / len(scores) if scores else 0.0
        def condition(code, observed, operator, threshold, triggered, message):
            return {'id': code, 'observed': observed, 'operator': operator, 'threshold': threshold,
                    'triggered': bool(triggered), 'explanation': message}
        conditions = [
            condition('MEAN_SCORE', avg_risk, '>=', .70, avg_risk >= .70,
                      f"Mean model score {avg_risk:.3f} exceeds study review threshold 0.70"),
            condition('HISTORICAL_CLUSTER', cluster, '==', 1, cluster == 1,
                      "Historical Cluster=1 screening flag. Check the cluster-free intake results."),
            condition('AMOUNT_MODEL_UNITS', amount, '>', 15000, amount > 15000,
                      f"Amount exceeds study screening threshold {format_model_money(15000)}"),
            condition('AMOUNT_INCOME_RATIO', amount / income if income > 0 else None, '>', .40,
                      income > 0 and amount / income > .40,
                      "Amount/income exceeds study screening ratio 0.40; not evidence of fraud"),
            condition('EMERGENCY_AMOUNT', {'type': claim_type, 'amount_model_units': amount}, 'type == Emergency AND amount <',
                      200, claim_type == 'Emergency' and amount < 200,
                      f"Emergency amount below study threshold {format_model_money(200)}; request itemization"),
            condition('AGE_ROUTINE_AMOUNT', {'age': age, 'type': claim_type, 'amount_model_units': amount},
                      'age > 80 AND type == Routine AND amount >', 8000,
                      age > 80 and claim_type == 'Routine' and amount > 8000,
                      "Age/type/amount study rule triggered; verify records before any action"),
        ]
        flags = [row['explanation'] for row in conditions if row['triggered']]
        if not scores:
            verdict = "FLAGGED_FOR_INVESTIGATION"
            flags.append("No valid measured model predictions supplied")
        elif avg_risk >= 0.80 or len(flags) >= 3:
            verdict = "ESCALATED_TO_SIU"
        elif avg_risk >= 0.45 or flags:
            verdict = "FLAGGED_FOR_INVESTIGATION"
        else:
            verdict = "APPROVED"
        # Fraction of the six policy conditions triggered, not empirical accuracy.
        policy_support = min(len(flags), 6) / 6
        return {
            "success": True,
            "engine": "Local Review Rules",
            "provider": "heuristic",
            "verdict": verdict, "adjudication_decision": verdict,
            "confidence_score": round(policy_support, 3),
            "confidence_kind": "policy_support_not_calibrated",
            "consensus_ml_risk": round(avg_risk, 4),
            "clinical_reasoning": (
                f"Study policy output: {verdict}. Mean of {len(scores)} available model scores is {avg_risk:.3f}; "
                f"{len(flags)} screening indicators were recorded. A reviewer must verify the underlying "
                "records before any claim action. APPROVED routes to routine human review."
            ),
            "financial_risk_assessment": (
                f"Submitted amount under the configured mapping: {format_model_money(amount)}. Actual recoverable loss is unknown."
            ),
            "flagged_indicators": flags,
            "recommended_actions": [
                "A human reviewer should verify itemized services and source records before any claim action.",
                "Use cluster-free intake model scores and document any disagreement with the study policy.",
            ],
            "model_used": "Rule-Based Expert Adjudicator",
            "requires_human_review": True,
            'policy_trace': {
                'input': {'amount_model_units': amount, 'income_model_units': income,
                          'age': age, 'type': claim_type, 'historical_cluster': cluster},
                'conditions': conditions, 'valid_model_count': len(scores), 'mean_score': avg_risk,
                'model_scores': [{'model': name, 'score': row['probability']} for name, row in ml_results.items()
                                 if isinstance(row, dict) and valid_probability(row.get('probability'))],
                'flag_count': len(flags), 'missing_model_evidence': not scores,
                'routing': {'specialist_mean_cutoff': .80, 'specialist_flag_count': 3, 'manual_mean_cutoff': .45,
                            'any_flag_requires_review': True, 'no_models_requires_review': True},
                'scope': 'Historical baseline-29 study policy; Cluster is an unsupported historical signal. Intake XAI is separate.',
            },
        }
