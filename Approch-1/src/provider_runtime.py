"""Bounded provider I/O with exact-packet caching and worker-shared cooldowns."""
from contextvars import ContextVar
import json
import math
import sqlite3
from threading import BoundedSemaphore
from urllib.parse import urlsplit

import requests

from .config import LLM_MAX_CONCURRENCY_PER_WORKER, LLM_CACHE_TTL_SECONDS
from .runtime_state import cache_key, cached_response, cache_response, cooldown_remaining, set_cooldown

LANGUAGE = ContextVar('provider_language', default='en-IN')
REQUEST_USER_ID = ContextVar('provider_request_user_id', default=None)
LOCALES = ('en-IN','hi-IN','kn-IN','ta-IN','te-IN','mr-IN','bn-IN')
_slots = BoundedSemaphore(LLM_MAX_CONCURRENCY_PER_WORKER)


def language_from_header(header):
    for candidate in header.split(','):
        code = candidate.split(';')[0].strip().lower()
        for locale in LOCALES:
            if code in (locale.lower(), locale[:2]):
                return locale
    return 'en-IN'


def provider_key(url, packet):
    parsed = urlsplit(url)
    model = packet.get('model') or parsed.path.split('/models/')[-1].split(':')[0]
    return f'{parsed.netloc}/{model}'


def cloud_allowed():
    from .privacy import has_cloud_consent
    return has_cloud_consent(REQUEST_USER_ID.get())


def contains_image(value):
    if isinstance(value, dict):
        return any(key in ('inline_data', 'inlineData', 'image_url', 'input_image') or contains_image(item)
                   for key, item in value.items())
    return isinstance(value, list) and any(contains_image(item) for item in value)


def _response(status, body, url, *, reason=None, cached=False):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(body,allow_nan=False).encode()
    response.encoding = 'utf-8'
    response.url = url
    response.headers['Content-Type'] = 'application/json'
    response.hf_local_reason = reason
    response.hf_cache_hit = cached
    return response


def provider_post(url, *, json: dict, **kwargs):
    """Mirror requests.post, but never queue behind a full per-worker LLM cap.

    Only consumer-validated responses are cached, via accept_response(). The
    exact JSON packet, destination, model and language enter the key; credentials
    do not. Database failure fails closed to local policy instead of an uncapped
    cloud call. No SQLite transaction spans network I/O.
    """
    if not cloud_allowed():
        return _response(403, {'error_code': 'CLOUD_CONSENT_REQUIRED'}, url,
                         reason='Optional cloud-summary consent is absent or withdrawn; local processing selected')
    if contains_image(json):
        return _response(403, {'error_code': 'CLOUD_DOCUMENT_BLOCKED'}, url,
                         reason='Only de-identified evidence summaries may leave this device; raw document images are blocked')
    language = LANGUAGE.get()
    model = provider_key(url,json)
    try:
        key = cache_key({'url':url,'packet':json},model,language)
        cached = cached_response(key,LLM_CACHE_TTL_SECONDS)
        if cached is not None:
            return _response(200,cached,url,cached=True)
        wait = cooldown_remaining(model)
        if wait:
            response = _response(429,{'error_code':'PROVIDER_COOLDOWN'},url,reason=f'Shared provider cooldown ({math.ceil(wait)} s remaining)')
            response.headers['Retry-After'] = str(math.ceil(wait))
            return response
    except Exception:
        return _response(503,{'error_code':'PROVIDER_STATE_UNAVAILABLE'},url,reason='Shared provider state unavailable; local policy selected')
    if not _slots.acquire(blocking=False):
        return _response(503,{'error_code':'LLM_BUSY'},url,reason='Per-worker LLM concurrency cap full; local policy selected')
    try:
        response = requests.post(url,json=json,**kwargs)
        response.hf_cache_hit = False
        response.hf_local_reason = None
        if response.status_code == 429:
            raw = response.headers.get('Retry-After','180')
            try: seconds = max(1.,min(86400.,float(raw)))
            except (ValueError,TypeError): seconds = 180.
            set_cooldown(model,seconds,'rate_limited')
        elif response.status_code >= 500:
            set_cooldown(model,30,'upstream_unavailable')
        if response.status_code == 200:
            response.hf_cache_record = (key,model,language)
        return response
    except requests.RequestException:
        set_cooldown(model,30,'network_unavailable')
        raise
    finally:
        _slots.release()


def accept_response(response):
    """Cache only after the caller has checked its endpoint-specific schema."""
    record = getattr(response,'hf_cache_record',None)
    if record:
        try:
            data = response.json()
            if isinstance(data,dict) and len(response.content) <= 2*1024*1024:
                cache_response(*record,data,LLM_CACHE_TTL_SECONDS)
        except (ValueError,TypeError,sqlite3.DatabaseError):
            pass
