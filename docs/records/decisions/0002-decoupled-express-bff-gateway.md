---
title: "ADR-0002: Implement Decoupled Node.js Express BFF Gateway"
description: Unify presentation communication, authentication proxying, and CORS handling through an Express BFF gateway.
quadrant: record
owner: "@jagadeshwar"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["M. Jagadeshwar"]
consulted: ["J. Ganesh", "B. Varshith"]
informed: ["Prof. Ramesh Athe"]
---

# 0002. Implement Decoupled Node.js Express BFF Gateway

## Context and Problem Statement

The platform comprises multiple independent microservices: Python ML service (`:8000`), Python Approach 1 Hub (`:8001`), Python Agentic service (`:8020`), and React 19 Frontend (`:5173`). Having the frontend browser communicate directly with three different Python microservices creates cross-origin resource sharing (CORS) friction, exposes internal microservice topologies to the client, and duplicates authentication logic.

## Decision Drivers

* Single origin entry point for the React SPA.
* Unified session authentication and cookie forwarding.
* Centralized request timeout and payload limits (1 MB limit, 20s/45s timeouts).

## Considered Options

* Direct browser-to-microservice communication with open CORS.
* NGINX reverse proxy.
* Node.js Express Backend-for-Frontend (BFF) Gateway (`backend/node-api`).

## Decision Outcome

Chosen option: "Node.js Express BFF Gateway", because it allows seamless TypeScript full-stack integration with React, embeds an isolated scrypt fallback store for offline continuity, and cleanly proxies requests to Python microservices.

### Consequences

* Good, because frontend only talks to `http://localhost:3000`.
* Good, because secrets and API keys are isolated on the server.
* Bad, because developers must run the Node gateway alongside Python microservices during full-stack development.

## More Information

* Evidence: `backend/node-api/src/server.ts`, `backend/node-api/src/routes/ml.ts`
