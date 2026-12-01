---
title: "Conceptual Explanation: Explainable AI & Additive Waterfall Attribution"
description: "Mathematical formulation of local feature attribution, waterfall decomposition, permutation importance, and clinical interpretability."
quadrant: explanation
audience: [data-scientist, clinical-auditor, developer, architect]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/xai.py", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# Conceptual Explanation: Explainable AI & Additive Waterfall Attribution

This document details the mathematical formulations, algorithmic implementations, and clinical compliance requirements governing the **Explainable AI (XAI)** systems in the platform.

---

## 1. Step-by-Step Waterfall Attribution Trace (ASCII View)

```
===================================================================================================================
                                  XAI WATERFALL ATTRIBUTION DECOMPOSITION (ASCII)
===================================================================================================================

  Target Claim: CLM-94021 (Billed: $9,450.00 | Income: $31,000.00 | Age: 52 | Specialty: Pediatrics)
  Target Model: XGBoost Tabular Classifier (Overall Champion)

  Step 0: Population Prior Base Risk (E[f(x)])
  =============================================================
  [ BASELINE ]  E[f(x)] = 0.0600 (6.0% Training Population Fraud Prevalence)
                │
                │ Feature Attributions:
                │
  Step 1: Financial Deviance Perturbation
  -------------------------------------------------------------
                ├─► [ +0.3420 ]  ClaimAmount = $9,450.00 (99th percentile for Routine billing)
                │   Cumulative Subtotal: 0.4020
                │
  Step 2: Actuarial Income Ratio Anomaly
  -------------------------------------------------------------
                ├─► [ +0.2810 ]  IncomeRatio = 30.48% (Exceeds extreme 20.0% threshold)
                │   Cumulative Subtotal: 0.6830
                │
  Step 3: Clinical Demographic Incongruence
  -------------------------------------------------------------
                ├─► [ +0.1850 ]  Specialty = Pediatrics paired with PatientAge = 52
                │   Cumulative Subtotal: 0.8680
                │
  Step 4: Submission Channel Risk
  -------------------------------------------------------------
                ├─► [ +0.0620 ]  SubmissionMethod = Paper (Lacks electronic claim pre-check)
                │   Cumulative Subtotal: 0.9300
                │
  Step 5: Mitigating Patient Demographics
  -------------------------------------------------------------
                ├─► [ -0.0423 ]  PatientEmploymentStatus = Employed (Verified policyholder)
                │   Cumulative Subtotal: 0.8877
                ▼
  =============================================================
  [ FINAL CALIBRATED PROBABILITY ]  P(Fraud | x) = 0.8877 (88.77%)
  [ ADJUDICATION VERDICT ]          ESCALATED_TO_SIU (High Priority Forensic Audit)
===================================================================================================================
```

---

## 2. Explainability Paradigms Mindmap

```mermaid
mindmap
  root((Explainable AI))
    ::icon(fa fa-magnifying-glass-chart)
    Global Interpretability
      Permutation Feature Importance
        Measures drop in PR-AUC
        Model-agnostic evaluation
        Evaluated on validation partition
      Tree Feature Importance
        Gini Impurity Reduction
        Mean split gain across B=300 trees
    Local Instance Interpretability
      Model Sensitivity Diagnostics
        Group delta: f(x) - f(x with group replaced)
        One-hot categories evaluated together
        Separates risk factors from mitigating factors
      Exact Additive Rule Attribution
        Approach 3 rule-based scoring
        Exact point contribution (+0.28, +0.14)
        Mathematical identity: Sum = Score Delta
      Tree SHAP (Optional)
        Exact Shapley values via TreeExplainer
        Game-theoretic local attribution
    Visual Presentation
      React Waterfall Chart
        Red bars: Risk-elevating factors
        Green bars: Mitigating protective factors
        Audit JSON export for tribunals
```

---

## 3. Mathematical Foundations

### 3.1 Local Grouped Sensitivity Decomposition (`Approch-1/src/xai.py`)

For each feature group $g$ (e.g. continuous `ClaimAmount`, or the one-hot binary block representing `ProviderSpecialty`), we compute the directional sensitivity delta $\Delta_g(x)$ by replacing the group coordinates with their empirical training-set baseline means $\mu_g$:

$$\Delta_g(x) = f(x) - f\left(x \setminus x_g \cup \mu_g\right)$$

- **Risk-Elevating Attribution ($\Delta_g > 0$):** Features whose presence increases the predicted fraud probability relative to the baseline population.
- **Mitigating / Protective Attribution ($\Delta_g < 0$):** Features whose values lower the predicted risk, indicating normal healthcare utilization patterns.

### 3.2 Exact Additive Rule Attribution (`Approach-3-Agentic-AI/app/services/xai_service.py`)

In the deterministic rule engine, the risk score is strictly additive:

$$\text{Score}_{\text{Raw}} = \text{BaseScore} + \sum_{r \in \text{Findings}} w_r$$

Where $\text{BaseScore} = 0.05$, $w_{\text{HIGH}} = 0.28$, and $w_{\text{MEDIUM}} = 0.14$. If the score exceeds $\text{Cap} = 0.96$, a proportional normalization factor $S$ scales every activated rule:

$$S = \frac{\text{Cap} - \text{BaseScore}}{\text{Score}_{\text{Raw}} - \text{BaseScore}}$$

Each rule's scaled contribution $w_r^* = w_r \times S$ is split evenly across the specific input fields $F_r$ that activated it:

$$\phi_{\text{feature}, j} = \sum_{r \in \text{Findings}: j \in F_r} \frac{w_r^*}{|F_r|}$$

This guarantees that:

$$\sum_{j} \phi_{\text{feature}, j} = \text{FinalScore} - \text{BaseScore}$$

Unlike heuristic SHAP approximations, this identity holds **identically with zero approximation error**.

---

## 4. Implementation Code Snippets

### 4.1 Instance Attribution Function (`Approch-1/src/xai.py`)

```python
# Approch-1/src/xai.py (Production Implementation)
import numpy as np

def explain_single_claim(
    claim_vector: np.ndarray,
    feature_names: list,
    baseline_vector: np.ndarray,
    model,
    top_k: int = 6
) -> dict:
    """Computes directional attribution deltas delta_g = f(x) - f(x with group replaced)."""
    x = np.asarray(claim_vector, dtype=float).reshape(1, -1)
    base_prob = float(model.predict_proba(x)[0, 1])

    # Feature grouping map (maps nominal groups to one-hot indices)
    group_indices = {
        'ClaimAmount': [0],
        'PatientAge': [1],
        'PatientIncome': [2],
        'PatientGender': [3, 4],
        'ProviderSpecialty': [5, 6, 7, 8, 9],
        'PatientMaritalStatus': [10, 11, 12, 13],
        'PatientEmploymentStatus': [14, 15, 16, 17],
        'ClaimType': [18, 19, 20, 21],
        'ClaimSubmissionMethod': [22, 23, 24],
        'Cluster': [25]
    }

    deltas = {}
    for group_name, idx_list in group_indices.items():
        x_perturbed = x.copy()
        # Replace group with training baseline mean
        x_perturbed[0, idx_list] = baseline_vector[idx_list]
        perturbed_prob = float(model.predict_proba(x_perturbed)[0, 1])
        # Delta: how much risk does this feature group add?
        deltas[group_name] = round(base_prob - perturbed_prob, 4)

    # Separate risk factors from protective factors
    risk_factors = sorted([(k, v) for k, v in deltas.items() if v > 0], key=lambda x: x[1], reverse=True)
    mitigating_factors = sorted([(k, v) for k, v in deltas.items() if v < 0], key=lambda x: x[1])

    return {
        "base_prediction": round(base_prob, 4),
        "top_risk_factors": risk_factors[:top_k],
        "mitigating_factors": mitigating_factors[:top_k],
        "deltas": deltas
    }
```

**Evidence:** `Approch-1/src/xai.py`, `Approach-3-Agentic-AI/app/services/xai_service.py`, `documentation/guides/03_APPROACH_1_CLASSICAL_ML.md`
