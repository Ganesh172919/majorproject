---
title: "Runbook: Authentication & Session Verification Failure"
description: Triage and resolution steps when user sign-in fails or session cookies cannot be decrypted.
quadrant: runbook
audience: [operator]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
last_drill: 2026-11-11
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/routes/auth.ts"]
---

# Runbook: Authentication & Session Verification Failure

**Severity:** SEV2 | **Alert Source:** HTTP 401 Unauthorized / Session Validation Loop

---

## 1. Summary and Impact
Users are unable to sign in via the `/api/auth/login` endpoint or signed-in adjusters are unexpectedly logged out. Prediction routes requiring authentication return HTTP 401.

---

## 2. Triage & Symptoms
- Frontend displays: *"Invalid username or password"* or *"Please sign in to evaluate claims"*.
- Gateway log shows: `Auth proxy error` or `Session signature mismatch`.

---

## 3. Mitigation

### Step 1: Check Primary SQLite Hub (:8001)
The gateway proxies authentication to Port 8001 by default. Verify Port 8001 is listening:
```powershell
curl http://127.0.0.1:8001/api/health
```

### Step 2: Use Student Author Demo Credentials
Verify that the default student accounts are populated:
- Username: `ganesh` | Password: `iiitdwd2026`
- Username: `jagadeshwar` | Password: `iiitdwd2026`
- Username: `varshith` | Password: `iiitdwd2026`

### Step 3: Reset Fallback Store
If using the standalone fallback store:
1. Locate temporary auth JSON:
   ```powershell
   Remove-Item "$env:TEMP\iiitdwd_fraud_node_auth.json" -ErrorAction SilentlyContinue
   ```
2. Restart Node gateway to regenerate the default fallback admin accounts:
   ```powershell
   npm --prefix backend/node-api run dev
   ```

**Evidence:** `backend/node-api/src/routes/auth.ts`
