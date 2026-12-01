<!-- code: MRM | title: Model Risk Management Policy | version: 2026.1 -->
# Model Risk Management Policy

This policy applies model-risk practice, in the spirit of the US Federal Reserve's SR 11-7 guidance on model risk management, to the study's screening models.

## 1.1 Inventory
Every model in use is listed with its checkpoint file, checksum, feature contract, training data, validation results and owner. A model that is not in the inventory is not used to route claims.

## 1.2 Validation before use
A model is validated on data it was not trained on, with the decision threshold chosen on a validation split and performance reported on a separate test split or by repeated cross-validation with confidence intervals. Validation includes calibration, a cost analysis, a subgroup analysis and a check for shortcut features.

## 2.1 Monitoring
Input drift is measured with the population stability index. Values below 0.10 are stable, 0.10 to 0.25 call for investigation, and above 0.25 call for revalidation. Score drift, alert rates and reviewer dispositions are tracked over time.

## 2.2 Limits of use
The study models are trained on a synthetic workbook whose labels follow a two-field rule. They must not be used to decide real claims. Any pilot requires an independently labelled sample from the insurer and a fresh validation.

## 3.1 Human oversight
Models recommend a review route. Reviewers decide. Overrides are recorded with a reason and are reviewed as part of monitoring.

## 3.2 Excluded data
Post-adjudication fields such as claim status, and identifiers such as claim, patient and provider IDs, never enter a model. Protected attributes are monitored for disparate outcomes.
