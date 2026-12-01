---
title: "Domain Model: Health Insurance Claims and Fraud Typology"
description: "Conceptual explanation of health insurance claims adjudication, fraudulent billing typologies, and clinical screening heuristics."
quadrant: explanation
audience: [developer, auditor, ai-engineer, data-scientist]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# Domain Model: Health Insurance Claims and Fraud Typology

This document details the healthcare claims domain, the lifecycle of a medical claim, the taxonomy of insurance fraud detected by the platform, and how clinical screening rules translate domain anomalies into quantitative fraud signals.

---

## 1. The Healthcare Claim Lifecycle

A health insurance claim is an itemized bill submitted by a healthcare provider (hospital, clinic, or physician) to an insurance payer for medical services rendered to an insured patient.

```mermaid
flowchart TD
    Patient([Patient Encounter]) --> Provider[Provider Bills Services]
    Provider --> Intake[1. Intake & Schema Validation\nDual-Case Pydantic Contract]
    Intake --> FeatureEng[2. Feature Transformation\nStandardScaler + One-Hot Encoding]
    FeatureEng --> MultiModel[3. Multi-Paradigm Scoring\nClassical ML + PyTorch DL + Agent K]
    MultiModel --> XAIDecomp[4. XAI Waterfall Decomposition\nExact Additive Attribution]
    MultiModel --> ClinicalRules[5. Deterministic Screening\n7 Policy Rulebook]
    ClinicalRules --> LLMTriage[6. LLM Clinical Decision Engine\nOpenRouter / Gemini / Heuristic Fallback]
    LLMTriage --> Verdict{Adjudication Verdict}
    Verdict -->|Low Risk| Approve[APPROVED: Fast-Track Payment]
    Verdict -->|Moderate Risk| Flag[FLAGGED: Routine Desk Review]
    Verdict -->|High Anomaly| Escalate[ESCALATE: SIU Forensic Audit]
    Verdict -->|Blatant Breach| Deny[DENIED: Rejection Notice]
    Approve --> Human[Human Adjudicator Sign-Off]
    Flag --> Human
    Escalate --> Human
    Deny --> Human
```

In accordance with CMS guidelines and GDPR Article 22, the platform acts as an **advisory decision-support system**. Final authorization of payment or formal denial of legal coverage requires human adjudicator validation.

---

## 2. Fraud Typologies and Actuarial Patterns

The platform is designed to identify five primary categories of healthcare claims fraud:

### 2.1 Upcoding and Care Setting Inflation
- **Mechanism:** Billing for a more intensive level of service than was actually delivered. For instance, billing a routine wellness consultation as an inpatient emergency encounter, or claiming extensive surgical debridement for minor wound dressing.
- **Signal in Data:** Extreme `ClaimAmount` coupled with `ClaimType = 'Routine'` ($\ge \$6,500$) or unusual procedures billed under routine codes.

### 2.2 Unbundling
- **Mechanism:** Fragmenting bundled clinical care packages (which carry negotiated discount rates) into multiple independent claim items to artificially inflate aggregate provider reimbursement.
- **Signal in Data:** High frequency of multiple correlated procedure codes submitted on the same claim intake date.

### 2.3 Actuarial Income Disproportionality
- **Mechanism:** In commercial and social insurance schemes, claim amounts that drastically exceed a patient's annual earnings indicate identity impersonation, phantom patient billing, or collusive kickback schemes.
- **Signal in Data:** High ratio of `ClaimAmount` to `PatientIncome`:
  - $\ge 20\%$ triggers `INCOME_RATIO_EXTREME` (HIGH risk, $+0.28$).
  - $12.5\% - 20\%$ triggers `INCOME_RATIO_ELEVATED` (MEDIUM risk, $+0.14$).
  - Low income ($\le \$53,000$) paired with high claim ($\ge \$6,000$) triggers `HIGH_VALUE_LOW_INCOME`.

### 2.4 Clinical Demographic Mismatch
- **Mechanism:** Billing specialty-restricted treatments to patients outside the specialty's clinical demographic.
- **Signal in Data:** `ProviderSpecialty = 'Pediatrics'` billed for adult patients (`PatientAge >= 19`) triggers `SPECIALTY_AGE_MISMATCH`.

### 2.5 Submission Channel Vulnerability
- **Mechanism:** Exploiting manual, paper-based claim processing queues that lack automated electronic data interchange (EDI) rule validation.
- **Signal in Data:** High-value claims ($\ge \$8,000$) submitted via `ClaimSubmissionMethod = 'Paper'` trigger `MANUAL_PAPER_HIGH_VALUE`.

---

## 3. Mathematical Grounding of the Rule Engine

The deterministic rule engine evaluates 7 domain heuristics to compute an exact additive score:

$$\text{Fraud Risk Score} = \min\left(0.05 + 0.28 \times N_{\text{HIGH}} + 0.14 \times N_{\text{MEDIUM}}, 0.96\right)$$

- **Base Risk Floor ($0.05$):** Reflects baseline actuarial risk in any medical population.
- **Maximum Ceiling ($0.96$):** Preserves epistemic humility; no purely automated heuristic outputs absolute certainty ($1.0$).
- **Exact Attribution:** Unlike perturbation-based SHAP approximations, each rule's contribution to the final risk score is known analytically and partitioned equally among the input fields it reads.

**Evidence:** `documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md`, `Approach-3-Agentic-AI/app/services/xai_service.py`
