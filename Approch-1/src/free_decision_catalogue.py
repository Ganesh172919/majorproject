"""Public price evidence for the fixed Decisions allowlist; never uses an API key."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from threading import Lock
import time

import requests

CATALOGUE_URL = 'https://openrouter.ai/api/v1/models?output_modalities=decisions'
SNAPSHOT = Path(__file__).with_name('free_decision_snapshot.json')
_lock = Lock()
_cached = None
_checked = 0.0


def zero_priced(pricing):
    if not isinstance(pricing, dict) or not {'prompt', 'completion'} <= pricing.keys():
        return False
    try:
        return all(not isinstance(value, bool) and Decimal(str(value)).is_finite()
                   and Decimal(str(value)) == 0 for value in pricing.values())
    except (InvalidOperation, TypeError, ValueError):
        return False


def project_catalogue(payload, checked_at=None):
    from .structured_decisions import DECISION_MODELS
    rows = payload.get('data')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Missing public model catalogue')
    by_id = {row.get('id'): row for row in rows if isinstance(row, dict)}
    projected = []
    for model, label in DECISION_MODELS.items():
        row = by_id.get(model)
        pricing = row.get('pricing') if row else None
        free = bool(row and zero_priced(pricing))
        projected.append({'id': model, 'name': label, 'listed': row is not None,
                          'zero_priced': free, 'pricing': pricing,
                          'status': 'listed_zero_price' if free else 'not_listed' if row is None else 'not_zero_price',
                          'context_length': row.get('context_length', 0) if row else 0})
    return {'checked_at_utc': checked_at or datetime.now(timezone.utc).isoformat(),
            'source_url': CATALOGUE_URL, 'models': projected,
            'source_sha256': hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()}


def catalogue(refresh=False):
    """Explicit refresh only; offline page loads use the dated bundled observation.

    Coalesce refreshes for 60 seconds per worker. Refresh failure never turns
    historical price evidence into a live availability claim.
    """
    global _cached, _checked
    with _lock:
        if refresh and (not _cached or time.monotonic() - _checked >= 60):
            try:
                with requests.Session() as session:
                    session.trust_env = False
                    with session.get(CATALOGUE_URL, timeout=(2, 2), stream=True, allow_redirects=False) as response:
                        response.raise_for_status()
                        body = bytearray()
                        started = time.monotonic()
                        for chunk in response.iter_content(16384):
                            body.extend(chunk)
                            if len(body) > 2 * 1024 * 1024 or time.monotonic() - started > 5:
                                raise ValueError('Public catalogue exceeds size limit')
                        _cached = project_catalogue(json.loads(body))
                        _cached['observation'] = 'live_public_catalogue'
                        _checked = time.monotonic()
            except (requests.RequestException, ValueError, TypeError, KeyError):
                previous = dict(_cached or json.loads(SNAPSHOT.read_text(encoding='utf-8')))
                return {**previous, 'observation': 'historical_snapshot',
                        'inference_availability_verified': False, 'paid_fallback_allowed': False,
                        'refresh_error': 'Public catalogue could not be refreshed; inference availability remains unverified.'}
        result = dict(_cached or json.loads(SNAPSHOT.read_text(encoding='utf-8')))
    result.setdefault('observation', 'historical_snapshot')
    result['inference_availability_verified'] = False
    result['paid_fallback_allowed'] = False
    return result
