# Research Audit: Health Insurance Claim Fraud Benchmark

Generated 2026-12-01T10:39:19+00:00 by `submission/scripts/research_audit.py` (workbook SHA-256 `952b6e23c9845b90…`, 4500 claims, prevalence 0.060).

This report is generated from code. Re-run the script to reproduce every number.

## 1. Shortcut audit

All observed workbook labels agree with a post-hoc two-field rule: PatientIncome <= 52776.375 and ClaimAmount > 7462.89990234375. The depth-2 tree was fitted and evaluated on all 4,500 rows. This is an in-sample shortcut diagnostic, not held-out performance or proof of how the labels were generated.

A depth-2 decision tree on `ClaimAmount` and `PatientIncome` misclassifies **0 of 4500** workbook rows. Fraud claims have amounts of at least 7,465.07 and incomes of at most 52,769.09.

```text
|--- PatientIncome <= 52776.38
|   |--- ClaimAmount <= 7462.90
|   |   |--- class: 0
|   |--- ClaimAmount >  7462.90
|   |   |--- class: 1
|--- PatientIncome >  52776.38
|   |--- class: 0
```

Near-perfect internal scores are consistent with recovery of this simple observed separation. They do not establish clinical fraud detection or synthetic-data origin. Feature-removal results probe dependence on these inputs.

## 2. Repeated cross-validation with confidence intervals

Design: RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=2026); each training fold is split 80/20; models fit on 80 %, the F1 threshold and isotonic calibration are fitted on the 20 % calibration part, never on the test fold. Intervals: t interval with the Nadeau-Bengio corrected variance (1/k + n_test/n_train).

| Feature set | Model | AP (95% CI) | ROC-AUC | F1 | ECE raw → isotonic | Savings, Bayes rule | Savings, amount only |
|---|---|---|---|---|---|---|---|
| shortcut_rule | DepthTwoTree | 0.990 [0.975, 1.000] | 0.996 | 0.994 | 0.001 → 0.002 | 0.973 | 0.785 |
| intake | LogisticRegression | 0.895 [0.854, 0.935] | 0.992 | 0.771 | 0.045 → 0.007 | 0.954 | 0.785 |
| intake | RandomForest | 0.999 [0.997, 1.000] | 1.000 | 0.989 | 0.036 → 0.001 | 0.977 | 0.785 |
| intake | XGBoost | 0.996 [0.987, 1.000] | 0.999 | 0.990 | 0.001 → 0.001 | 0.975 | 0.785 |
| intake | HistGradientBoosting | 0.992 [0.979, 1.000] | 0.998 | 0.984 | 0.001 → 0.001 | 0.976 | 0.785 |
| no_amount | LogisticRegression | 0.251 [0.211, 0.290] | 0.894 | 0.343 | 0.184 → 0.014 | 0.900 | 0.785 |
| no_amount | RandomForest | 0.264 [0.218, 0.310] | 0.898 | 0.364 | 0.084 → 0.015 | 0.917 | 0.785 |
| no_amount | XGBoost | 0.273 [0.231, 0.315] | 0.900 | 0.366 | 0.079 → 0.013 | 0.915 | 0.785 |
| no_amount | HistGradientBoosting | 0.275 [0.241, 0.309] | 0.899 | 0.367 | 0.059 → 0.015 | 0.914 | 0.785 |
| no_income | LogisticRegression | 0.243 [0.209, 0.277] | 0.894 | 0.358 | 0.184 → 0.014 | 0.902 | 0.785 |
| no_income | RandomForest | 0.247 [0.224, 0.270] | 0.894 | 0.366 | 0.084 → 0.013 | 0.913 | 0.785 |
| no_income | XGBoost | 0.264 [0.227, 0.300] | 0.897 | 0.370 | 0.079 → 0.015 | 0.899 | 0.785 |
| no_income | HistGradientBoosting | 0.262 [0.227, 0.296] | 0.896 | 0.369 | 0.063 → 0.015 | 0.906 | 0.785 |
| no_amount_no_income | LogisticRegression | 0.062 [0.051, 0.072] | 0.480 | 0.102 | 0.428 → 0.024 | 0.777 | 0.785 |
| no_amount_no_income | RandomForest | 0.070 [0.058, 0.083] | 0.497 | 0.093 | 0.155 → 0.022 | 0.769 | 0.785 |
| no_amount_no_income | XGBoost | 0.073 [0.059, 0.087] | 0.513 | 0.100 | 0.196 → 0.025 | 0.768 | 0.785 |
| no_amount_no_income | HistGradientBoosting | 0.072 [0.056, 0.088] | 0.514 | 0.110 | 0.123 → 0.021 | 0.773 | 0.785 |

Savings use an investigation cost of 150 currency units. The Bayes rule reviews a claim when p × ClaimAmount ≥ 150, so it uses the amount even when the model does not. The amount-only column applies the same rule with the training base rate in place of p; the gap between the two columns is the model's own contribution.

Corrected resampled t-tests (AP) against the two-feature shortcut rule:

| Feature set | Model | Mean AP difference | p-value |
|---|---|---|---|
| intake | LogisticRegression | -0.0954 | 0.000134 |
| intake | RandomForest | +0.0093 | 0.185 |
| intake | XGBoost | +0.0057 | 0.415 |
| intake | HistGradientBoosting | +0.0023 | 0.765 |
| no_amount | LogisticRegression | -0.7393 | 0 |
| no_amount | RandomForest | -0.7259 | 0 |
| no_amount | XGBoost | -0.7174 | 0 |
| no_amount | HistGradientBoosting | -0.7149 | 0 |
| no_income | LogisticRegression | -0.7472 | 0 |
| no_income | RandomForest | -0.7431 | 0 |
| no_income | XGBoost | -0.7265 | 0 |
| no_income | HistGradientBoosting | -0.7286 | 0 |
| no_amount_no_income | LogisticRegression | -0.9283 | 0 |
| no_amount_no_income | RandomForest | -0.9197 | 0 |
| no_amount_no_income | XGBoost | -0.9172 | 0 |
| no_amount_no_income | HistGradientBoosting | -0.9181 | 0 |

Reading: with both shortcut fields present, no learned model beats the two-threshold rule. Removing `ClaimAmount` leaves the income signal; removing both fields drives average precision to the 0.06 prevalence, which is chance level. The other ten intake fields carry no measurable fraud signal in this workbook.

## 3. Calibration of the serving checkpoint

Model: submission/models/intake/XGBoost.joblib (28 intake features, no Cluster). isotonic regression fitted on the validation split (675 claims, 41 fraud labels).

| Scores | Brier | Log loss | ECE (equal-mass) |
|---|---|---|---|
| Raw XGBoost | 0.0009 | 0.0027 | 0.0013 |
| Isotonic | 0.0015 | 0.0204 | 0.0015 |

Selection rule: serve isotonic only if 5-fold cross-fitted validation Brier improves. Cross-fitted validation Brier: raw 0.0009, isotonic 0.0009. The portal serves **raw** scores. Recalibration cannot improve scores that are already close to 0 or 1, and isotonic regression fitted on 41 positives is coarse.

## 4. Conformal triage

class-conditional conformal-style sets; calibration = reused validation split. A prediction set containing both labels routes the claim to a human reviewer.

| Model | α | Fraud coverage | Legitimate coverage | Singleton | Ambiguous (human review) | Empty before arg-max fill |
|---|---|---|---|---|---|---|
| Intake XGBoost (served) | 0.05 | 100.0% | 99.8% | 100.0% | 0.0% | 5.8% |
| Intake XGBoost (served) | 0.10 | 100.0% | 99.8% | 100.0% | 0.0% | 9.5% |
| Intake XGBoost (served) | 0.20 | 100.0% | 99.8% | 100.0% | 0.0% | 24.3% |
| No-amount XGBoost | 0.05 | 100.0% | 93.5% | 75.1% | 24.9% | 0.0% |
| No-amount XGBoost | 0.10 | 92.5% | 87.9% | 89.5% | 10.5% | 0.0% |
| No-amount XGBoost | 0.20 | 75.0% | 81.7% | 100.0% | 0.0% | 4.1% |

An empty set receives the arg-max label. This can only increase empirical coverage. Validation reuse for score/calibration selection prevents a standard independent-calibration coverage guarantee; the table is descriptive only.

At α = 0.10 the served model gives a single label for 100.0% of test claims and both labels for 0.0%.

Under a weak signal (no-amount model, α = 0.10) 10.5% of claims receive both labels, with fraud coverage 92.5% and legitimate coverage 87.9%. This is the intended behaviour: uncertainty becomes human review instead of a confident wrong label.

With about 40 fraud labels per split, fraud-class coverage has wide sampling error.

## 5. Cost-sensitive evaluation

missed fraud costs its ClaimAmount; every review costs the investigation cost; a review is assumed to stop the payment of a fraudulent claim.

| Investigation cost | Savings, Bayes rule | Savings, F1 threshold | Savings, amount only | Savings, review all | Reviews (Bayes) | Reviews (amount only) |
|---|---|---|---|---|---|---|
| 25 | 0.996 | 0.997 | 0.953 | 0.952 | 49 | 651 |
| 50 | 0.994 | 0.994 | 0.911 | 0.904 | 45 | 623 |
| 100 | 0.988 | 0.988 | 0.840 | 0.807 | 41 | 559 |
| 150 | 0.982 | 0.982 | 0.783 | 0.711 | 41 | 507 |
| 300 | 0.965 | 0.965 | 0.697 | 0.421 | 41 | 354 |
| 500 | 0.941 | 0.941 | 0.522 | 0.036 | 41 | 113 |
| 1000 | 0.883 | 0.883 | 0.000 | -0.929 | 41 | 0 |

## 6. Subgroup audit (test split, validation F1 threshold)

| Attribute | Demographic parity difference | Equal opportunity difference | Equalized odds difference |
|---|---|---|---|
| PatientGender | 0.020 | 0.000 | 0.003 |
| AgeBand | 0.038 | 0.000 | 0.010 |
| PatientEmploymentStatus | 0.068 | 0.000 | 0.006 |
| PatientMaritalStatus | 0.039 | 0.000 | 0.006 |

These descriptive subgroup gaps do not identify their cause or establish fairness. Small subgroup positive counts and the workbook shortcut limit interpretation.

## 7. TreeSHAP attributions

XGBoost pred_contribs (exact TreeSHAP, log-odds units); one-hot columns summed per field; additivity check max error 5.55e-06.

| Field | mean abs TreeSHAP (intake) |
|---|---|
| ClaimAmount | 5.9749 |
| PatientIncome | 5.7157 |
| PatientEmploymentStatus | 0.3761 |
| PatientAge | 0.2830 |
| ClaimType | 0.1138 |
| ClaimMonth | 0.0866 |
| PatientMaritalStatus | 0.0778 |
| ClaimYear | 0.0599 |
| ProviderSpecialty | 0.0456 |
| ClaimDayOfWeek | 0.0215 |
| PatientGender | 0.0000 |
| ClaimSubmissionMethod | 0.0000 |

## 8. Temporal backtest

expanding-window rolling origin by calendar quarter; XGBoost on the 28 intake features; PSI compares each test quarter with the first three quarters (10 quantile bins). PSI < 0.10 stable, 0.10-0.25 moderate shift, > 0.25 major shift.

| Test quarter | Train claims | Test claims | Fraud | AP | F1 @0.5 | PSI amount | PSI income |
|---|---|---|---|---|---|---|---|
| 2023Q2 | 1645 | 594 | 36 | 0.991 | 0.986 | 0.011 | 0.017 |
| 2023Q3 | 2239 | 577 | 42 | 1.000 | 1.000 | 0.024 | 0.011 |
| 2023Q4 | 2816 | 573 | 36 | 1.000 | 0.986 | 0.042 | 0.027 |
| 2024Q1 | 3389 | 555 | 27 | 1.000 | 1.000 | 0.013 | 0.021 |
| 2024Q2 | 3944 | 514 | 26 | 1.000 | 1.000 | 0.048 | 0.025 |

## 9. What this means for the project

- Report the headline F1 together with the shortcut finding. The benchmark tests whether a model can learn an axis-aligned two-field rule, which every tree model does.
- The no-amount and no-amount-no-income ablations are the honest difficulty measurements.
- The Claim Intelligence module is an experimental extension. Its optional operations router is not mounted by the current webapp; these parameters do not replace the verified RandomForest selection.
- Source origin is undocumented. Simple label separation alone does not prove that the workbook is synthetic.

## References

- Nadeau, C., & Bengio, Y. (2003). Inference for the generalization error. Machine Learning, 52(3).
- Bouckaert, R., & Frank, E. (2004). Evaluating the replicability of significance tests for comparing learning algorithms. PAKDD.
- Vovk, V., Gammerman, A., & Shafer, G. (2005). Algorithmic Learning in a Random World. Springer.
- Bahnsen, A. C., Aouada, D., & Ottersten, B. (2014). Example-dependent cost-sensitive logistic regression for credit scoring. ICMLA.
- Lundberg, S. M., et al. (2020). From local explanations to global understanding with explainable AI for trees. Nature Machine Intelligence, 2.
- Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. KDD.
- Geirhos, R., et al. (2020). Shortcut learning in deep neural networks. Nature Machine Intelligence, 2.
