"""Provider controls use fake HTTP responses only; no external requests or keys."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
from threading import Event, Lock, BoundedSemaphore
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Approch-1'))
from src import database as db, provider_runtime as runtime
import requests

URL='https://fixture.invalid/decisions'

def reply(status=200):
    response=requests.Response();response.status_code=status
    response._content=json.dumps({'fixture':'validated'}).encode()
    response.headers['Retry-After']='60'
    return response


class ProviderRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.original=db.DATABASE_PATH
        db.DATABASE_PATH=str(Path(self.temp.name)/'disposable.db');db.init_db()
        # Transport tests use only fake HTTP; consent policy is exercised by
        # test_privacy_controls with real disposable consent records.
        self.consent_patch = patch.object(runtime, 'cloud_allowed', return_value=True)
        self.consent_patch.start()

    def tearDown(self):
        self.consent_patch.stop()
        db.DATABASE_PATH=self.original;self.temp.cleanup()

    def test_only_validated_exact_packet_and_language_hits_cache(self):
        packet={'model':'fixture-model','state':{'risk_votes':1}}
        with patch.object(runtime.requests,'post',side_effect=lambda *a,**k:reply()) as post:
            first=runtime.provider_post(URL,json=packet,timeout=1)
            runtime.accept_response(first)
            cached=runtime.provider_post(URL,json=packet,timeout=1)
            self.assertTrue(cached.hf_cache_hit);self.assertEqual(post.call_count,1)
            token=runtime.LANGUAGE.set('hi-IN')
            try:runtime.provider_post(URL,json=packet,timeout=1)
            finally:runtime.LANGUAGE.reset(token)
            self.assertEqual(post.call_count,2)
            runtime.provider_post(URL,json={**packet,'state':{'risk_votes':2}},timeout=1)
            self.assertEqual(post.call_count,3)

    def test_unaccepted_reply_is_not_cached(self):
        with patch.object(runtime.requests,'post',side_effect=lambda *a,**k:reply()) as post:
            for _ in range(2):runtime.provider_post(URL,json={'model':'fixture'},timeout=1)
            self.assertEqual(post.call_count,2)

    def test_full_cap_returns_labelled_fallback_without_network(self):
        release=Event();both_started=Event();lock=Lock();active=0;peak=0
        def slow(*args,**kwargs):
            nonlocal active,peak
            with lock:
                active+=1;peak=max(peak,active)
                if active==2:both_started.set()
            if not release.wait(10):raise AssertionError('Fixture release timed out')
            with lock:active-=1
            return reply()
        with patch.object(runtime,'_slots',BoundedSemaphore(2)),patch.object(runtime.requests,'post',side_effect=slow) as post:
            with ThreadPoolExecutor(10) as pool:
                first=[pool.submit(runtime.provider_post,URL,json={'model':'fixture','n':n},timeout=1) for n in range(2)]
                self.assertTrue(both_started.wait(5))
                try:
                    rest=[pool.submit(runtime.provider_post,URL,json={'model':'fixture','n':n},timeout=1) for n in range(2,10)]
                    results=[future.result(timeout=5) for future in rest]
                    self.assertTrue(all(r.status_code==503 and r.json()['error_code']=='LLM_BUSY' for r in results))
                    self.assertTrue(all('concurrency cap full' in r.hf_local_reason for r in results))
                    self.assertEqual(post.call_count,2)
                finally:release.set()
                self.assertTrue(all(f.result().status_code==200 for f in first))
        self.assertEqual(peak,2)

    def test_provider_429_prevents_second_network_attempt(self):
        with patch.object(runtime.requests,'post',return_value=reply(429)) as post:
            runtime.provider_post(URL,json={'model':'fixture'},timeout=1)
            second=runtime.provider_post(URL,json={'model':'fixture','different':'packet'},timeout=1)
            self.assertEqual(second.status_code,429)
            self.assertIn('Shared provider cooldown',second.hf_local_reason)
            self.assertEqual(post.call_count,1)


if __name__=='__main__':unittest.main(verbosity=2)
