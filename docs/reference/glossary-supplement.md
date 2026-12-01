---
title: "Glossary Supplement: AI and Fraud Detection Terms"
description: "Additional domain-specific and AI/ML terminology supplement to the main technical glossary."
quadrant: reference
audience: [developer, auditor, ai-engineer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["docs/reference/glossary.md", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# Glossary Supplement: AI and Fraud Detection Terms

This supplement expands upon the foundational terms defined in the [Main Technical Glossary](glossary.md), providing formal definitions for specialized algorithms, heuristic rules, and architectural patterns introduced across the platform.

---

## 1. Advanced Machine Learning and Statistical Terms

- **Exact Additive Attribution:** An explainable AI methodology used in rule-based risk engines (such as Approach 3) where each triggered heuristic's contribution to the total risk score is known analytically. Unlike Shapley-value approximations (SHAP) or gradient-based saliency maps, the sum of individual feature impacts exactly equals the delta between the baseline score and the final score.
- **Cost-Sensitive Learning:** An algorithmic formulation where misclassification costs are non-uniform across classes. For health insurance fraud, false negatives (missed fraud) carry substantially higher penalties than false positives, implemented via `scale_pos_weight = 15.67` or `class_weight='balanced'`.
- **Epistemic Uncertainty:** Model uncertainty arising from a lack of knowledge or sparsity of training instances in a specific region of the feature space. In our Random Forest implementation, ensemble variance across individual tree probability outputs ($\sigma^2_{\text{ensemble}}$) directly measures epistemic doubt.
- **Average Precision (PR-AUC):** The weighted mean of precisions achieved at each threshold, with the increase in recall from the previous threshold serving as the weight. In severe class imbalance ($6.0\%$ prevalence), PR-AUC is the gold-standard metric for evaluating ranking quality.
- **Stratified K-Fold Cross-Validation:** A partitioning technique ensuring that each validation fold contains approximately the same percentage of minority fraud samples as the complete dataset, preventing zero-variance validation folds.

---

## 2. Specialized Fraud and Clinical Rule Concepts

- **Setting of Care Inflation:** An actuarial fraud mechanism where outpatient or routine encounters are fraudulently coded as intensive inpatient or emergency admissions to command elevated base reimbursement.
- **Income-to-Claim Disproportionality:** An actuarial deviance indicator measuring the ratio of billed medical expenses to a patient's documented annual income ($\text{Ratio} = \frac{\text{ClaimAmount}}{\text{PatientIncome}} \times 100\%$). Ratios exceeding $20\%$ strongly correlate with identity theft or phantom clinic billing.
- **Intake Regime:** The 28-feature input validation protocol that excludes the synthetic `Cluster` column, representing the realistic data available at initial claim submission prior to retrospective cohort grouping.
- **Baseline Regime:** The 29-feature evaluation protocol that incorporates retrospective cohort clustering for historical pattern benchmarking.
- **Specialty-Demographic Incongruence:** A clinical rule checking whether billed provider specialties match physiological patient attributes (e.g., pediatricians billing for patients aged $\ge 19$).

---

## 3. Platform Architecture and Governance Terms

- **Circuit-Breaker Cooldown:** An automated reliability pattern implemented in `ClaimDecisionModel`. When an upstream cloud LLM responds with HTTP 429 (Rate Limit), the provider is placed into a timed cooldown window (`180` seconds) and traffic is automatically rerouted to alternative providers.
- **Untrusted Reviewer Demarcation:** A prompt injection defense mechanism where arbitrary text notes entered by claims adjusters are explicitly quarantined within untrusted delimiter tags before dispatch to cloud language models.
- **Zero-Dependency Laboratory:** An operational deployment mode (Port `:8080`) that executes all classical and deep neural network models purely in local Python memory without requiring Node.js, database connections, or internet access.
- **BFF Gateway (Backend-for-Frontend):** The Express API gateway (`:3000`) dedicated to aggregating microservice endpoints, terminating CORS, and serving the React 19 single-page application.

**Evidence:** `docs/reference/glossary.md`, `Approach-3-Agentic-AI/app/services/xai_service.py`, `Approch-1/src/decision_model.py`
