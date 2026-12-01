---
title: "AI Reference: Agent K Forensic Consensus Tools"
description: Complete tool definitions, schemas, side effects, and permissions for the 7-tool autonomous forensic consensus graph.
quadrant: reference
audience: [ai-engineer, security, auditor]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/agent_k/", "SUBMISSION_VERIFICATION_REPORT.md"]
---

# AI Reference: Agent K Forensic Consensus Tools

This document specifies the 7 tools utilized by the autonomous forensic agent ("Agent K") to evaluate claims and produce deliberative consensus reports.

---

## Tool 1: `intake_validation_tool`
- **Purpose:** Verifies presence, bounds, and typing of all intake fields.
- **Side Effects:** None (read-only validation).
- **Failure Behavior:** Emits schema error and halts downstream execution if critical values are missing.

## Tool 2: `specialty_benchmark_tool`
- **Purpose:** Compares claimed procedure amounts against statistical historical distributions for the provider's specialty.
- **Side Effects:** None.
- **Risk Assessment:** Flags deviations $> 2.5\sigma$ from specialty median.

## Tool 3: `peer_retrieval_tool`
- **Purpose:** Executes nearest-neighbor retrieval across the empirical claims corpus to identify identical or highly similar billing patterns.
- **Side Effects:** Reads local SQLite / memory vector index.

## Tool 4: `counterfactual_generator_tool`
- **Purpose:** Computes minimum perturbation required to flip the claim from Fraud to Legitimate (e.g. lowering amount by \$2,400).
- **Side Effects:** None.

## Tool 5: `temporal_velocity_tool`
- **Purpose:** Analyzes filing frequency and time-of-week patterns to detect automated billing surges.
- **Side Effects:** None.

## Tool 6: `clinical_consistency_tool`
- **Purpose:** Validates diagnosis and procedure compatibility (e.g. adult patient under pediatrics).
- **Side Effects:** None.

## Tool 7: `evidence_synthesizer_tool`
- **Purpose:** Aggregates findings from tools 1-6, computes final consensus risk score, and generates audit rationale.
- **Side Effects:** Appends structured record to `claims_audit` table.

**Evidence:** `Approch-1/src/agent_k/`, `SUBMISSION_VERIFICATION_REPORT.md`
