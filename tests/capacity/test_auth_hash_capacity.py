"""Hash admission must stay bounded without reducing the password work factor."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
from threading import Barrier,BoundedSemaphore,Event,Lock
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Approch-1'))
from src import database as db


class AuthHashCapacityTests(unittest.TestCase):
    def test_two_slots_bound_four_callers_and_preserve_600k_rounds(self):
        self.check_slots(2)

    def test_four_slots_bound_eight_callers_and_preserve_600k_rounds(self):
        self.check_slots(4)

    def check_slots(self, slots):
        callers=2*slots
        release=Event();slots_entered=Event();ready=Barrier(callers);lock=Lock()
        active=0;peak=0;iterations=[]
        def fake_pbkdf2(algorithm,password,salt,rounds):
            nonlocal active,peak
            with lock:
                active+=1;peak=max(peak,active);iterations.append(rounds)
                if active==slots:slots_entered.set()
            try:
                if not release.wait(5):raise TimeoutError('Test release was not signalled')
                return bytes(32)
            finally:
                with lock:active-=1
        def one():
            ready.wait(timeout=5)
            return db.hash_password('SyntheticOnly123','0'*32)
        with patch.object(db,'_hash_slots',BoundedSemaphore(slots)),patch.object(db.hashlib,'pbkdf2_hmac',side_effect=fake_pbkdf2):
            with ThreadPoolExecutor(max_workers=callers) as pool:
                futures=[pool.submit(one) for _ in range(callers)]
                try:self.assertTrue(slots_entered.wait(5))
                finally:release.set()
                hashes=[future.result(timeout=5) for future in futures]
        self.assertEqual(peak,slots)
        self.assertEqual(iterations,[600000]*callers)
        self.assertTrue(all(value.startswith('pbkdf2_sha256$600000$') for value in hashes))


if __name__=='__main__':unittest.main()
