---
title: "ADR-0009: Scrypt-Based Dual Session Authentication over Stateless JWT"
description: "Architectural decision on utilizing stateful session cookies with scrypt password hashing and SQLite/JSON dual-store rather than stateless JWTs."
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

# 0009. Scrypt-Based Dual Session Authentication over Stateless JWT

## Context and Problem Statement

The platform requires an authentication and session mechanism spanning the React 19 Frontend (`:5173`), the Node.js Express BFF Gateway (`:3000`), and the Approach 1 Python Research Hub (`:8001`). In healthcare claims adjudication, audit logs must tie directly to specific reviewer accounts. Stateless JSON Web Tokens (JWT) are widely used in microservice architectures, but introduce significant operational drawbacks for local evaluations: complex token revocation, vulnerability to token theft in browser storage (`localStorage`), lack of server-side session termination, and unnecessary complexity during local faculty demonstrations.

## Decision Drivers

* **Zero External IAM Dependency:** The system must run 100% offline without connecting to Auth0, Firebase, or external OIDC providers.
* **Unified Session Across Multi-Port Services:** A user signing into the React dashboard (`:5173`) must share an authenticated session with the Approach 1 Hub (`:8001`) without re-authenticating.
* **Brute-Force Resistance:** Password hashing must be memory-hard and timing-safe.
* **Graceful Degradation:** The Node.js gateway must remain fully functional for local testing even if the upstream Python database is temporarily restarted.

## Considered Options

* **Option 1: Stateless JSON Web Tokens (JWT) in LocalStorage**
* **Option 2: Redis-Backed Distributed Session Store**
* **Option 3: Scrypt-Based Dual Session Cookie (`hf_session`) with SQLite Primary and Local JSON Fallback** (Chosen)

## Decision Outcome

Chosen option: **Option 3**, because it combines robust security (`scrypt` with 16-byte random salt, 64-byte key length, and constant-time comparison via `crypto.timingSafeEqual`) with dual-store resilience.

### Implementation Details

1. **Primary Session Layer:** The Express Gateway forwards the `hf_session` cookie directly to the Approach 1 FastAPI/SQLite backend (`claims_decision.db`), allowing shared user identity and evaluation history across `:5173` and `:8001`.
2. **Fallback Local Store:** If the Python service is offline, Node.js transparently switches to a local file store at `os.tmpdir()/iiitdwd_fraud_node_auth.json`.
3. **Password Security:** Hashes are generated via `crypto.scryptSync(password, salt, 64)` and verified with `crypto.timingSafeEqual`, preventing timing attacks.
4. **Demo Mode:** When `ENABLE_DEMO_LOGIN=true`, an automatic demo account (`demo_user`) is provisioned to allow seamless viva inspection.

### Consequences

* **Good:** No cloud identity costs or network dependencies.
* **Good:** Cookie-based session handling (`HttpOnly`, `SameSite=Lax`) protects against XSS token harvesting.
* **Good:** Timing attacks on password verification are computationally mitigated by `timingSafeEqual`.
* **Bad:** Horizontal scaling across multiple Node.js gateway instances would require a shared session store (e.g., Redis). Acceptable for local single-node demonstration architecture.

### Confirmation

Verified in:
- `backend/node-api/src/routes/auth.ts`: `hashPassword` and `verifyPassword` using `crypto.scryptSync`.
- `Approch-1/src/database.py`: SQLite `user_accounts` table.
- Browser test suite: `Approch-1/scripts/browser_verify_complete_suite.py` exercises session cookie authentication.

## More Information

**Evidence:** `backend/node-api/src/routes/auth.ts`, `Approch-1/src/database.py`, `Approch-1/src/auth_and_chat.py`
