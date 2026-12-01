---
title: "ADR-0010: Cost-Sensitive Loss Weighting and Resampling Strategy for Severe Class Imbalance"
description: "Architectural decision on utilizing exact inverse-prevalence cost weighting (scale_pos_weight = 15.67) and targeted resampling over naive downsampling."
quadrant: record
owner: "@ganesh"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["J. Ganesh", "M. Jagadeshwar", "B. Varshith"]
consulted: ["Prof. Ramesh Athe"]
informed: ["IIIT Dharwad Mini-Project 2 Evaluation Board"]
---

# 0010. Cost-Sensitive Loss Weighting and Resampling Strategy for Severe Class Imbalance

## Context and Problem Statement

The ground truth dataset `Health Insurance Fraud Claims.xlsx` comprises 4,500 claims with only 270 confirmed fraudulent instances ($6.0\%$ positive prevalence vs $94.0\%$ legitimate claims, an imbalance ratio of $15.67:1$). Standard unweighted classification algorithms (e.g., standard cross-entropy or unweighted Gini impurity) achieve $94\%$ accuracy simply by predicting all claims as legitimate, while failing to catch a single fraudulent claim ($Recall = 0\%$). We must choose a rigorous, leak-free strategy to handle this acute imbalance across Classical ML, Deep Learning, and Agentic paradigms.

## Decision Drivers

* **Zero Fraud Misses (Maximizing Recall):** In healthcare fraud adjudication, false negatives (unflagged fraudulent claims) cost insurers millions, whereas false positives can be resolved by routine investigator review.
* **Preservation of Authentic Feature Variance:** Synthetic data generation techniques (such as SMOTE) run the risk of generating synthetic instances in non-convex spaces across orthogonal one-hot encoded categories.
* **Information Retention:** Naive majority downsampling would discard over 3,900 authentic legitimate claims, discarding valuable clinical distribution information.
* **Exact Mathematical Grounding:** Weighting multipliers must be analytically derived directly from the empirical training partition.

## Considered Options

* **Option 1: Random Majority Undersampling** — Reduce negative class to 270 instances to achieve 1:1 balance.
* **Option 2: Synthetic Minority Over-sampling Technique (SMOTE)** — Synthesize artificial minority samples in the continuous feature space.
* **Option 3: Exact Cost-Sensitive Loss Weighting ($w = 15.67$) with Stratified Splitting** (Chosen)

## Decision Outcome

Chosen option: **Option 3**, because analytical cost weighting penalizes missed fraud cases by exactly $15.67\times$ without discarding real data or introducing synthetic tabular artifacts.

### Mathematical Derivation

1. **Stratified Partitioning:** Training ($70\%$, $N=3,150$), validation ($15\%$, $N=675$), and holdout testing ($15\%$, $N=450$) preserve the exact $6.0\%$ fraud prevalence via `StratifiedKFold`.
2. **XGBoost & LightGBM:** We configure `scale_pos_weight` to the exact ratio of legitimate to fraudulent instances:
   $$\text{scale\_pos\_weight} = \frac{N_{\text{legitimate}}}{N_{\text{fraud}}} = \frac{4230}{270} = 15.6667 \approx 15.67$$
3. **Random Forest & Scikit-learn Models:** We configure `class_weight='balanced'`, which scales sample weights inversely to class frequencies:
   $$w_1 = \frac{N}{2 \times N_{\text{pos}}} = \frac{3150}{2 \times 189} \approx 8.3333, \quad w_0 = \frac{N}{2 \times N_{\text{neg}}} = \frac{3150}{2 \times 2961} \approx 0.5319$$
   $$\frac{w_1}{w_0} = \frac{2961}{189} \approx 15.67$$
4. **PyTorch Tabular Architectures:** Loss is computed using `torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([15.67]))`.

### Consequences

* **Good:** XGBoost achieves **100% recall** ($27/27$ fraud cases caught in holdout test set) and an $F_1$-score of **0.9877**.
* **Good:** Zero authentic patient claims are discarded.
* **Good:** PR-AUC and ROC-AUC curves are evaluated on true, undisturbed test distributions.
* **Bad:** Predicted probabilities from weighted loss functions require careful calibration if interpreted as strict actuarial Bayesian priors; raw scores represent risk-adjusted decision utilities.

### Confirmation

Verified in:
- `Approch-1/src/models/xgboost_model.py`: `scale_pos_weight = 15.67`
- `Approch-1/src/models/random_forest.py`: `class_weight = 'balanced'`
- `Approch-2-DL/scripts/dl_common.py`: `pos_weight = 15.67`
- `SUBMISSION_VERIFICATION_REPORT.md`: Benchmark metrics table.

## More Information

**Evidence:** `Approch-1/src/preprocessor.py`, `Approch-1/src/models/xgboost_model.py`, `Approch-2-DL/scripts/dl_common.py`
