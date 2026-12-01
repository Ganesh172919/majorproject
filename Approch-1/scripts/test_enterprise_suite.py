import urllib.request
import json
import http.cookiejar
import sys

cookie_jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))

tests = []

def run_test(name, url, method="GET", data=None):
    try:
        req = urllib.request.Request(url, method=method)
        if data:
            req.add_header("Content-Type", "application/json")
            body = json.dumps(data).encode("utf-8")
        else:
            body = None
        with opener.open(req, data=body, timeout=10) as res:
            raw = res.read()
            code = res.status
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except Exception:
                parsed = f"Binary/Non-JSON, bytes={len(raw)}"
            tests.append((name, code, True, str(parsed)[:80]))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        tests.append((name, e.code, False, body[:80]))
    except Exception as e:
        tests.append((name, "ERR", False, str(e)[:80]))

# 1. Health checks across all 5 ports
run_test("1. Hub :8001 /api/health", "http://127.0.0.1:8001/api/health")
run_test("2. ML-service :8000 /health", "http://127.0.0.1:8000/health")
run_test("3. Agentic :8020 /health", "http://127.0.0.1:8020/health")
run_test("4. Node Gateway :3000 /api/health", "http://127.0.0.1:3000/api/health")
run_test("5. React Vite :5173 /", "http://127.0.0.1:5173/")

import time

unique_user = f"inv_{int(time.time())}"

# 2. Node Gateway Auth
run_test("6. Node Auth Register", "http://127.0.0.1:3000/api/auth/register", method="POST",
         data={"full_name": "Test Investigator", "username": unique_user, "email": f"{unique_user}@iiitdwd.ac.in", "password": "Password@123", "role": "Investigator"})
run_test("7. Node Auth Login", "http://127.0.0.1:3000/api/auth/login", method="POST",
         data={"identifier": unique_user, "password": "Password@123"})
run_test("8. Node Auth Me", "http://127.0.0.1:3000/api/auth/me")
run_test("9. Node Claims History", "http://127.0.0.1:3000/api/claims/my-history")

# 3. Predictions via Node Gateway
sample_claim = {
    "ClaimAmount": 18500.0,
    "ClaimDate": "2026-04-10",
    "PatientAge": 58,
    "PatientGender": "M",
    "ProviderSpecialty": "Cardiology",
    "PatientIncome": 42000.0,
    "PatientMaritalStatus": "Married",
    "PatientEmploymentStatus": "Employed",
    "ClaimType": "Inpatient",
    "ClaimSubmissionMethod": "Online",
    "Cluster": 1
}
run_test("10. Node ML Predict (XGBoost)", "http://127.0.0.1:3000/api/ml/predict?model=XGBoost", method="POST", data=sample_claim)
run_test("11. Node DL Predict (CNN1D)", "http://127.0.0.1:3000/api/dl/predict?model=CNN1D", method="POST", data=sample_claim)
run_test("12. Node Agentic Predict", "http://127.0.0.1:3000/agentic/predict", method="POST", data=sample_claim)

# 4. Multi-Model Chat
run_test("13. Node Multi-Model Chat", "http://127.0.0.1:3000/api/chat", method="POST",
         data={"message": "Compare XGBoost and CNN1D performance on realistic intake", "target": "all"})

# 5. IEEE Paper PDF download check
run_test("14. IEEE Paper PDF (:8001)", "http://127.0.0.1:8001/api/paper/pdf")

print("\n" + "="*85)
print(f"{'TEST SUITE NAME':<35} | {'STATUS':<6} | {'PASS?':<5} | {'RESPONSE PREVIEW'}")
print("-" * 85)
all_pass = True
for name, code, passed, preview in tests:
    # Accept 409 on register if user already exists from earlier test
    if "Register" in name and code in (200, 409):
        passed = True
    print(f"{name:<35} | {str(code):<6} | {str(passed):<5} | {preview}")
    if not passed:
        all_pass = False
print("=" * 85)
print("OVERALL VERIFICATION:", "ALL PASSED [14/14]" if all_pass else "SOME FAILED")
sys.exit(0 if all_pass else 1)
