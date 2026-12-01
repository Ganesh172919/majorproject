---
title: "ADR-0006: Zero-Dependency Client-Side Browser Laboratory"
description: Enable instant offline evaluation across 4 experimental regimes using a pure JavaScript matrix inference engine.
quadrant: record
owner: "@jagadeshwar"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["M. Jagadeshwar", "J. Ganesh"]
consulted: ["Prof. Ramesh Athe"]
informed: ["Project Examiners"]
---

# 0006. Zero-Dependency Client-Side Browser Laboratory

## Context and Problem Statement

Evaluating complex machine learning models typically requires a complete Python server environment with PyTorch, CUDA, Uvicorn, and Scikit-learn. To ensure maximum reproducibility for academic evaluation and portable viva defense, an evaluator should be able to run inference without installing any Python or server packages.

## Decision Drivers

* Instant portability: Works in any modern browser on a USB drive or static web host.
* Numerical fidelity: Must replicate Scikit-learn and PyTorch inference with mathematical precision.
* Offline evaluation across 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`).

## Considered Options

* Host a public cloud server.
* Bundle an ONNX web runtime.
* Implement pure JavaScript matrix inference engine (`engine.mjs`) with zero dependencies.

## Decision Outcome

Chosen option: "Pure JavaScript matrix inference engine", implemented in `submission/website/dist/engine.mjs`.

### Consequences

* Good, because it achieves numerical parity with Python pipelines to $\le 4.42 \times 10^{-7}$ maximum absolute floating-point error.
* Good, because the entire laboratory runs entirely inside the browser without calling any backend server.
* Bad, because pre-trained model weights must be exported into JSON matrix representations (`submission/website/dist/models/`).

## More Information

* Evidence: `submission/website/dist/engine.mjs`, `submission/deliverables/PROJECT_LOGBOOK.md`
