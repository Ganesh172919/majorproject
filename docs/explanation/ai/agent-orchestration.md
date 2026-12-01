---
title: "AI Explanation: Agentic Orchestration & Forensic Consensus"
description: "Architectural comparison of the 7-tool deliberative consensus graph (Agent K) versus the deterministic 6-agent forensic chain."
quadrant: explanation
audience: [ai-engineer, architect, auditor, developer]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/app/api/predict.py", "Approch-1/src/agentic_engine.py", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# AI Explanation: Agentic Orchestration & Forensic Consensus

This document details the design, execution graphs, mathematical signal fusion, and trade-offs of the two agentic paradigms implemented in the platform:
1. **Agent K Deliberative Consensus Engine (`Approch-1/src/agentic_engine.py` on Port `:8001`):** A 7-tool dynamic graph that performs peer retrieval, counterfactual perturbation, and multi-model consensus.
2. **Approach 3 Sequential Forensic Chain (`Approach-3-Agentic-AI/app/api/predict.py` on Port `:8020`):** A high-throughput, deterministic 6-agent pipeline providing exact additive attribution.

---

## 1. Multi-Agent Architectural Overview (ASCII Diagram)

```
===================================================================================================================
                                      AGENTIC PARADIGM COMPARISON (ASCII)
===================================================================================================================

 [ PARADIGM A: AGENT K DELIBERATIVE CONSENSUS GRAPH (:8001) ]
 
       +───────────────────────────────────────────────────────+
       |             1. Intake Validation & Normalizer         |
       +───────────────────────────┬───────────────────────────+
                                   │
       +───────────────────────────┼───────────────────────────+
       │                           │                           │
       ▼                           ▼                           ▼
 +───────────────+       +───────────────────+       +───────────────────+
 | 2. Intake     |       | 3. Historical     |       | 4. Deterministic  |
 |    Suite (ML/ |       |    KNN Search     |       |    Clinical Rules |
 |    DL Models) |       |    (K=5 Neighbors)|       |    (7 Heuristics) |
 +───────┬───────+       +─────────┬─────────+       +─────────┬─────────+
         │                         │                           │
         └─────────────────────────┼───────────────────────────┘
                                   │
                                   ▼
       +───────────────────────────────────────────────────────+
       |             5. Counterfactual Amount Perturbation     |
       +───────────────────────────┬───────────────────────────+
                                   │
                                   ▼
       +───────────────────────────────────────────────────────+
       |             6. Multi-Signal Evidence Fusion           |
       |  (ML Tree + DL Neural + KNN Proximity + Rule Flags)   |
       +───────────────────────────┬───────────────────────────+
                                   │
                                   ▼
       +───────────────────────────────────────────────────────+
       |             7. SIU Investigation Packet Synthesis     |
       |  (Gemini 3.5 Flash-Lite / Groq / Fallback Summary)    |
       +───────────────────────────────────────────────────────+


 [ PARADIGM B: APPROACH 3 SEQUENTIAL 6-AGENT DETERMINISTIC CHAIN (:8020) ]

  +─────────────+    +─────────────+    +─────────────+    +─────────────+    +─────────────+    +─────────────+
  | Ingestion   |───>| Validation  |───>| Risk Scorer |───>| XAI         |───>| Decision    |───>| Audit       |
  | Agent       |    | Agent       |    | Agent       |    | Explainer   |    | Policy      |    | Agent       |
  | (Aliasing)  |    | (Bounds)    |    | (7 Rules)   |    | (Exact Sum) |    | (Triage)    |    | (Ring Buf)  |
  +─────────────+    +─────────────+    +─────────────+    +─────────────+    +─────────────+    +─────────────+
      Latency:          Latency:           Latency:           Latency:           Latency:           Latency:
      ~0.3 ms            ~0.2 ms            ~0.6 ms            ~0.5 ms            ~0.4 ms            ~0.5 ms
===================================================================================================================
```

---

## 2. Agentic Capabilities Mindmap

```mermaid
mindmap
  root((Agentic Forensics))
    ::icon(fa fa-robot)
    Agent K Engine :8001
      Intake Suite
        5 Classical ML Checkpoints
        3 PyTorch DL Checkpoints
        28-Feature Intake Regime
      Peer Similarity Retrieval
        K-Nearest Neighbors K=5
        Standardized Euclidean Metric
        4,500 Empirical Claims Search
      Counterfactual Sensitivity
        Perturbs ClaimAmount (+-20%, +-50%)
        Measures Score Gradient
      Multi-Signal Fusion
        Consensus Weighted Confidence
        SIU Executive Memo Generation
    Approach 3 Forensic Chain :8020
      Sequential 6-Agent Pipeline
        Ingestion: PascalCase/camelCase Aliasing
        Validation: Domain Vocabulary Bounds
        Risk Scorer: 7 Rule Screening Formula
        XAI Explainer: Exact Additive Partition
        Decision Policy: Routine, Manual, SIU Triage
        Audit Agent: SHA-256 Hashed Audit Rings
      Mathematical Guarantees
        Latency Under 3 ms
        Bounded Risk: 0.05 to 0.96
        Zero Non-Deterministic Drift
```

---

## 3. Paradigm Comparison: Deliberative Graph vs Deterministic Chain

| Dimension | Agent K (7-Tool Dynamic Graph) | Approach 3 (6-Agent Chain) |
|---|---|---|
| **Primary Goal** | Deep forensic adjudication of high-value, ambiguous claims | Real-time high-throughput screening of incoming claim feeds |
| **Execution Architecture** | Deliberative graph with KNN retrieval and counterfactual search | Pure sequential deterministic pipeline |
| **Average Latency** | $45.0\text{ ms}$ (CPU) | $2.5\text{ ms}$ (CPU) |
| **Throughput Ceiling** | $\approx 25\text{ claims / sec}$ | $\approx 2,000\text{ claims / sec}$ |
| **Explainability Method** | Clinical reflection narrative and nearest-neighbor precedent | Exact additive rule attribution (proportional breakdown) |
| **Network Dependency** | Local compute + optional Gemini 3.5 summary | $100\%$ Offline; Zero external network dependencies |
| **Target Port** | `:8001` (`Approch-1/src/agentic_engine.py`) | `:8020` (`Approach-3-Agentic-AI/app/api/predict.py`) |

---

## 4. Signal Fusion Formulation (Agent K)

In `Approch-1/src/agentic_engine.py`, Agent K combines heterogeneous signals using a weighted consensus fusion operator:

$$\text{Risk}_{\text{Fused}} = \alpha \cdot \text{Score}_{\text{Tree}} + \beta \cdot \text{Score}_{\text{DL}} + \gamma \cdot \text{Similarity}_{\text{KNN Fraud}} + \delta \cdot \text{RulePenalty}$$

Where:
- $\alpha = 0.35$ (Classical tree ensemble weight, calibrated to XGBoost champion reliability).
- $\beta = 0.25$ (Tabular deep learning weight).
- $\gamma = 0.20$ (Proportion of 5 nearest historical neighbours that were confirmed fraudulent).
- $\delta = 0.20$ (Normalized severity penalty from clinical rule activations).

If a high claim amount triggers the clinical rulebook, but the 5 nearest historical neighbours with identical procedures were confirmed legitimate, the KNN component ($\gamma$) dynamically dampens the score, preventing false positive adjudicator alerts.

---

## 5. Implementation Code Snippets

### 5.1 Historical 5-NN Peer Similarity Search (`Approch-1/src/agentic_engine.py`)

```python
# Approch-1/src/agentic_engine.py (Production Implementation)
from sklearn.neighbors import NearestNeighbors
import numpy as np

def find_similar_historical_claims(claim_dict: dict, k: int = 5) -> dict:
    """Performs K=5 historical nearest-neighbor search over 4,500 empirical claims."""
    index_bundle = get_historical_knn_index()
    knn: NearestNeighbors = index_bundle["knn"]
    X_matrix = index_bundle["X_matrix"]
    raw_df = index_bundle["raw_df"]

    # Transform current claim into 28-feature intake vector
    x_vec = transform_intake_claim(claim_dict)
    distances, indices = knn.kneighbors(x_vec, n_neighbors=k)

    neighbors = []
    fraud_count = 0
    for dist, idx in zip(distances[0], indices[0]):
        row = raw_df.iloc[idx].to_dict()
        is_fraud = bool(row.get("FraudLabel") == 1)
        if is_fraud:
            fraud_count += 1
        neighbors.append({
            "claim_id": row.get("ClaimID", f"HIST-{idx}"),
            "similarity_score": round(float(1.0 / (1.0 + dist)), 4),
            "claim_amount": float(row.get("ClaimAmount", 0.0)),
            "fraud_label": is_fraud,
            "specialty": row.get("ProviderSpecialty")
        })

    return {
        "k": k,
        "fraud_neighbor_count": fraud_count,
        "peer_fraud_ratio": round(fraud_count / k, 2),
        "neighbors": neighbors
    }
```

### 5.2 Exact Additive Attribution Engine (`Approach-3-Agentic-AI/app/services/xai_service.py`)

```python
# Approach-3-Agentic-AI/app/services/xai_service.py (Production Implementation)
BASE_SCORE = 0.05
SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}
SCORE_CAP = 0.96

RULE_FEATURES = {
    "INCOME_RATIO_EXTREME": ("claim_amount", "patient_income"),
    "INCOME_RATIO_ELEVATED": ("claim_amount", "patient_income"),
    "SPECIALTY_AGE_MISMATCH": ("provider_specialty", "patient_age"),
    "ROUTINE_BILLING_SPIKE": ("claim_type", "claim_amount"),
    "EMERGENCY_UNDER_BILLING": ("claim_type", "claim_amount"),
    "HIGH_VALUE_LOW_INCOME": ("claim_amount", "patient_income"),
    "MANUAL_PAPER_HIGH_VALUE": ("submission_method", "claim_amount"),
}

class XAIExplainer:
    """Exact additive attribution of rule-based fraud risk."""
    def explain_prediction(self, input_data: dict, findings: list) -> dict:
        raw = BASE_SCORE + sum(SEVERITY_WEIGHT.get(f.get("severity", ""), 0.0) for f in findings)
        scale = (SCORE_CAP - BASE_SCORE) / (raw - BASE_SCORE) if raw > SCORE_CAP else 1.0

        per_feature = {k: 0.0 for k in input_data}
        rule_contributions = []

        for finding in findings:
            weight = SEVERITY_WEIGHT.get(finding.get("severity", ""), 0.0) * scale
            fields = RULE_FEATURES.get(finding.get("rule", ""), ())
            rule_contributions.append({
                "rule": finding.get("rule"),
                "severity": finding.get("severity"),
                "contribution": round(weight, 4),
                "features": list(fields)
            })
            for name in fields:
                per_feature[name] = per_feature.get(name, 0.0) + weight / max(len(fields), 1)

        return {
            "feature_importances": {k: {"value": input_data.get(k), "impact": round(per_feature.get(k, 0.0), 4)} for k in input_data},
            "rule_contributions": rule_contributions,
            "base_score": BASE_SCORE,
            "score": round(min(raw, SCORE_CAP), 4),
            "method": "exact additive rule attribution"
        }
```

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approch-1/src/agentic_engine.py`, `Approach-3-Agentic-AI/app/services/xai_service.py`
