# Healthcare Claims Fraud Detection Research Manuscript

J. Ganesh (23BDS024), B. Varshith (23BDS011), M. Jagadeshwar (23BDS033)
Faculty adviser: Prof. Ramesh Athe, IIIT Dharwad
Evidence review: 11 November 2026

> Internal student benchmark. Synthetic billing documents. Human review required.

A Multi-Tiered Framework for Healthcare Claims Fraud Detection: Benchmarking Classical ML, Tabular Deep Learning, Agentic AI, and LLM Decision Intelligence

| J. Ganesh1st Student Investigator (23BDS024)Dept. of Data Science & AIIIIT Dharwad, Karnataka, India 23BDS024 | B. Varshith2nd Student Investigator (23BDS011)Dept. of Data Science & AIIIIT Dharwad, Karnataka, India 23BDS011 | M. Jagadeshwar3rd Student Investigator (23BDS033)Dept. of Data Science & AIIIIT Dharwad, Karnataka, India 23BDS033 | Prof. Ramesh Athe4th Faculty Adviser & SupervisorDept. of Data Science & AIIIIT Dharwad, Karnataka, India ramesh@iiitdwd.ac.in |
| --- | --- | --- | --- |

Abstract - This student project connects classical ML, tabular DL, an auditable agentic workflow and decision support in one local interface. The supplied workbook contains 4,500 claims, including 270 fraud labels. Retrospective experiments compare shared baseline, intake, no-amount and chronological regimes. Strong tree scores coexist with a poor Autoencoder result (F1 0.0299), demonstrating the difference between supervised classification and reconstruction anomalies. A separate balanced 100-case execution cohort exercises saved models, synthetic bills, audit persistence and offline failover. It is an internal demonstration sample that may overlap training data, not independent clinical validation. Provider telemetry distinguishes live calls from deterministic responses. We report uncertainty in dataset origin, Cluster construction, calibration and external validity. The work is an educational benchmark and reproducible software demonstration, not an autonomous insurer adjudication system.

Index Terms—Healthcare Fraud Detection, Class Imbalance, XGBoost, Tabular Deep Learning, Agentic AI, Explainable AI, Large Language Models, Special Investigations Unit.

## I. INTRODUCTION

Healthcare insurance fraud drains substantial resources from public and private payers worldwide through deceptive provider and subscriber practices, including phantom procedures, unbundled billing, diagnostic upcoding, and demographic anomalies. Manual post-payment auditing suffers from prohibitive adjudication delays: claims are frequently reimbursed months before retrospective reviews commence, while Special Investigations Unit (SIU) analysts experience severe triage fatigue from excessive false-positive queues.

The prototype ranks incoming claim vectors for human review. False negatives can miss fraud labels and false positives can create review work. No operational error costs are measured here. Four engineering questions guide the local demonstration: imbalance, leakage risk, uncertain cohort tags and inspectable outputs.

• Severe Class Imbalance: Only 270 of 4,500 claims (6.0%) carry fraud labels; optimizing raw accuracy yields trivial majority predictors with zero fraud recall [1].

• Post-Adjudication Target Leakage: Attributes such as ClaimStatus (Approved, Denied, Pending) originate after human review and induce illusory test metrics that collapse at intake [2].

• Intake Cluster Ablation & Concept Drift: Pre-computed cohort cluster assignments concentrate high-risk cohorts and must be ablated (28-feature contract) alongside chronological temporal validation to examine internal feature and date sensitivity.

• Regulatory Explainability: The student interface exposes input checks, score meaning, explanation method and provider provenance for human review. No legal compliance claim is made.

We implement an integrated student prototype with a shared claim schema, model inference, explanation displays and SQLite audit persistence. Four workspaces connect classical ML, five PyTorch architectures, bounded tool orchestration and decision-support narration. The running interpreter and provider status are recorded by current execution tests; historical experiments retain their original runtime manifests. A successful local demonstration does not establish production or clinical readiness.

![Research figure](figures/system_architecture.png)

Fig. 1. End-to-end four-approach healthcare fraud intelligence architecture integrating Classical ML (Tier 1), PyTorch DL, Autonomous Agentic AI, multi-provider LLM Decision Intelligence (Tier 2), and SQLite audit persistence.

## II. RELATED WORK

Tree ensembles and neural methods offer different tabular inductive biases. The broad experiments of Grinsztajn et al. [6] motivate comparing both, without establishing which will generalize to this workbook. Precision-recall analysis is useful under class imbalance [4], but all discrimination metrics require context about prevalence, partitions and threshold policy.

In structured tabular deep learning, Gorishniy et al. [5] and Grinsztajn et al. [6] observed that vanilla MLPs struggle on irregular decision boundaries unless equipped with architectural inductive biases—such as identity residual skip connections, localized 1D convolutions, focal or class-weighted loss objectives [18], or transformer attention across projected feature tokens [14]. However, quantitative comparisons across unclustered intake contracts and chronological drift splits remain under-explored in healthcare billing literature.

SHAP [7] supplies a formal attribution framework, while ReAct [17] motivates combining tools and language models. This prototype uses bounded tool orchestration. A directional contribution chart must not be represented as exact SHAP, and generated explanations do not independently validate billing necessity.

## III. DATASET ARCHITECTURE & LEAKAGE CONTROL

## A. Cohort Composition and Clinical Economics

The supplied workbook contains 4,500 rows: 4,230 Legitimate labels and 270 Fraud labels, spanning July 2022 to July 2024. Source origin, label collection procedure, currency and clinical adjudication criteria are undocumented. A SHA-256 hash establishes file identity, not authenticity or clinical validity. We therefore refer to workbook labels and dataset units rather than verified fraud or real insurance payouts.

Exploratory economic profiling reveals stark behavioral separation across payer segments: fraudulent claims cluster predominantly beneath a lower annual subscriber income bracket (mean $36,418.96, maximum $52,769.09) while invoicing substantially elevated billing amounts (mean $8,733.57 vs $4,776.80 for legitimate claims). Consequently, fraudulent submissions average 24.0% of stated patient annual income compared to only 5.5% among legitimate encounters.

![Research figure](figures/billing_amount_distribution.png)

Fig. 2. Empirical claim billing amount distributions stratified by target class (N = 4,500), revealing pronounced upper-tail inflation across fraudulent submissions.

## B. Strict Leakage Guard and Four-Regime Feature Contracts

We enforce a strict intake preprocessing contract isolating attributes genuinely observable prior to claim adjudication (Table I). Post-decision ClaimStatus and high-cardinality transactional identifiers (ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode, ProviderLocation) are dropped prior to feature encoding. ClaimDate is decomposed into ClaimYear, ClaimMonth, and ClaimDayOfWeek. Continuous predictors (7 baseline numerics) are standardized exclusively using training-split moments:

| zij = (xij − μj) / σj | (1) |
| --- | --- |

where mean μj and standard deviation σj are fitted strictly on Dtrain to eliminate cross-split statistical leakage. Combined with 22 one-hot binary indicators spanning six categorical predictors, the frozen tensor defines four evaluation regimes: Baseline (D = 29), Cluster-Ablated Intake (D = 28), Amount-Blinded Stress (D = 27), and Chronological Temporal Holdout (D = 28).

TABLE I. INTAKE FEATURE CONTRACT & LEAKAGE-EXCLUSION SPECIFICATION

| Feature Group | Attributes Included / Dropped | Dims | Regime Role |
| --- | --- | --- | --- |
| Leakage / IDs Dropped | ClaimStatus, ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode, ProviderLocation | 0 | Excluded in all splits |
| Numeric Intake Core | ClaimAmount, PatientAge, PatientIncome, Year/Month/DoW | 6 | All 4 regimes (z-norm) |
| Cohort Cluster Tag | Cluster (empirical billing segment) | 1 | Baseline (29) only |
| One-Hot Categoricals | Gender, Marital, Employment, Specialty, ClaimType, SubMethod | 22 | Clinical context |
| Evaluation Contracts | Baseline (29), Intake (28), No-Amount (27), Temporal (28) | 27–29 | Frozen preprocessor |

![Research figure](figures/income_vs_claim_amount_scatter.png)

Fig. 3. Bivariate frontier plotting PatientIncome against ClaimAmount across all 4,500 empirical claims, highlighting the disproportionate income-to-billing zone.

![Research figure](figures/cluster_fraud_distribution.png)

Fig. 4. Empirical Cohort Cluster fraud prevalence (Cluster 1: 24.27% incidence), directly motivating the 28-feature Cluster-ablated intake regime.

![Research figure](figures/correlation_matrix_heatmap.png)

Fig. 5. Pairwise Pearson correlation matrix across continuous, temporal, and cohort predictors prior to categorical one-hot expansion.

## IV. APPROACH 1 & APPROACH 2 MODELING

## A. Approach 1: Rewritten Classical ML Suite

Approach 1 serves five classical learners plus a separate scikit-learn DenseMLP reference. The stored random split contains 3,150 training, 675 validation and 675 test rows. Table III reads its saved default-threshold results. The shared four-regime experiment is reported separately at validation-selected thresholds. Historical test reuse makes these retrospective internal results.

1) Cost-Sensitive Logistic Regression: Minimizes L2-regularized weighted binary cross-entropy applying minority class penalty w1/w0 ≈ 15.67 (C = 1.0).

2) Balanced Random Forest: Aggregates B = 300 bootstrap Gini trees (max_depth = 12) optimizing variance reduction under class-balanced sample weights [9].

3) Regularized XGBoost: Optimizes a second-order regularized objective via Taylor expansion over K = 200 additive trees (max_depth = 5, scale_pos_weight = 15.67) [10]:

| L(t) ≈ Σi [gi ft(xi) + 1/2 hi ft(xi)2] + Ω(ft) | (2) |
| --- | --- |

4) SVM (RBF Kernel Score): Projects intake features into infinite-dimensional RBF space (C = 1.0) [12] with a bounded sigmoid score; fitted calibration is not assumed [13].

5) Histogram Gradient Boosting: Discretizes continuous attributes into 255 histogram buckets (max_depth = 6) for fast split evaluation [11], paired with gradient-boosted ensembles in 4-regime stress testing.

TABLE II. CLASSICAL ML & PYTORCH HYPERPARAMETER REGISTRY

| Model Family | Key Optimization & Structural Hyperparameters | Imbalance Handling |
| --- | --- | --- |
| Logistic Reg. / SVM | C = 1.0, L2 / RBF Kernel, sigmoid score, not assumed calibrated | Balanced weights |
| Random Forest | n_estimators = 300, max_depth = 12, Gini split | Balanced subsampling |
| XGBoost / HistGB | XGB: K = 200, depth = 5; HistGB: max_depth = 6 | scale_pos_weight = 15.67 |
| PyTorch (App. 2) | AdamW (lr = 10-3, wd = 10-4), batch = 128, Dropout 0.20, pat. 15 | BCE pos_weight = 15.67 |

TABLE III. APPROACH 1 SAVED TEST METRICS AT DEFAULT 0.5 THRESHOLD

| Model | Val F1 | Acc | Prec | Rec | Test F1 | ROCAUC | PRAUC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LogisticRegression | 0.8421 | 0.9644 | 0.6250 | 1.0000 | 0.7692 | 0.9950 | 0.9186 |
| RandomForest | 0.9877 | 0.9985 | 1.0000 | 0.9750 | 0.9873 | 1.0000 | 0.9994 |
| XGBoost | 0.9877 | 0.9985 | 0.9756 | 1.0000 | 0.9877 | 1.0000 | 1.0000 |
| SVM | 0.8916 | 0.9896 | 0.9231 | 0.9000 | 0.9114 | 0.9955 | 0.9252 |
| GradientBoosting | 1.0000 | 0.9985 | 0.9756 | 1.0000 | 0.9877 | 0.9992 | 0.9744 |
| DenseMLP | 0.9070 | 0.9867 | 0.8605 | 0.9250 | 0.8916 | 0.9959 | 0.9517 |

TABLE IV. FIVE-FOLD SUMMARY (FOLD-LOCAL PREPROCESSING, FIXED THRESHOLD)

| Model Architecture | CV F1 Score | CV PR-AUC | CV ROC-AUC |
| --- | --- | --- | --- |
| LogisticRegression | 0.7932 +/- 0.0285 | 0.9499 +/- 0.0150 | 0.9964 +/- 0.0011 |
| RandomForest | 0.9947 +/- 0.0073 | 0.9982 +/- 0.0041 | 0.9998 +/- 0.0004 |
| XGBoost | 0.9892 +/- 0.0148 | 0.9958 +/- 0.0094 | 0.9987 +/- 0.0030 |
| SVM | 0.8947 +/- 0.0285 | 0.9535 +/- 0.0166 | 0.9969 +/- 0.0007 |
| GradientBoosting | 0.9947 +/- 0.0072 | 0.9959 +/- 0.0091 | 0.9994 +/- 0.0013 |

## B. Approach 2: Five PyTorch Deep Learning Architectures

Approach 2 evaluates five specialized PyTorch neural topologies [15] trained on mini-batches of 128 claims via AdamW optimization (learning rate 1e-3, weight decay 1e-4), ReduceLROnPlateau scheduling, validation PR-AUC early stopping (patience = 15, max 100 epochs), and class-weighted binary cross-entropy with positive class weight w+ = 15.67:

| LBCE(y, σ(z)) = −[w+ y log σ(z) + (1 − y) log(1 − σ(z))] | (3) |
| --- | --- |

• Baseline MLP (4,033 params): Dense feed-forward cascade (29 → 64 → 32 → 1) with BatchNorm1d, SiLU activations, and Dropout (0.20) regularization (best epoch 34).

• ResidualMLP (18,625 params): Projects input features to width 64 across two identity skip blocks h(l+1) = ReLU(h(l) + F(h(l))) mitigating gradient attenuation (best epoch 42).

• 1D-CNN (15,345 params): Reshapes the 29-feature vector as a 1D signal convolved across two kernel-3 layers (channels 1 → 8 → 16) followed by flattened 464 → 32 → 1 projection (best epoch 41).

• TabTransformer (84,993 params): Projects each feature via learned embeddings (1 → 32) through 2 transformer encoder blocks (4 heads, dim_ff = 128) [14] (best epoch 25).

• Unsupervised Autoencoder (2,599 params): Symmetric bottleneck (29 → 32 → 10 → 32 → 29) trained strictly on legitimate claims (Y = 0), flagging elevated reconstruction error above τ = 0.1286:

| e(x) = || x − D(E(x)) ||22 | (4) |
| --- | --- |

TABLE V. APPROACH 2 PYTORCH ARCHITECTURAL COMPLEXITY & HELD-OUT CONFUSION PROFILES (N = 675)

| PyTorch Model | Params | Best Ep. | Prec | Rec | Test F1 | Confusion [TN, FP / FN, TP] |
| --- | --- | --- | --- | --- | --- | --- |
| MLP Baseline | 4,033 | 34 | 0.8478 | 0.9750 | 0.9070 | [628, 7 / 1, 39] |
| ResidualMLP | 18,625 | 42 | 0.8718 | 0.8500 | 0.8608 | [630, 5 / 6, 34] |
| 1D-CNN | 15,345 | 41 | 0.8333 | 1.0000 | 0.9091 | [627, 8 / 0, 40] |
| TabTransformer | 84,993 | 25 | 0.8333 | 1.0000 | 0.9091 | [627, 8 / 0, 40] |
| Autoencoder (Recon) | 2,599 | MSE 0.13 | 0.0370 | 0.0250 | 0.0299 | [609, 26 / 39, 1] |

![Research figure](figures/mlp_training_history.png)

Fig. 6. Approach 2 PyTorch MLP optimization curves tracking training/validation BCE loss convergence and PR-AUC early-stopping checkpoint selection at Epoch 34.

![Research figure](figures/mlp_pr_curve.png)

Fig. 7. Approach 2 PyTorch held-out Precision-Recall curve achieving AP = 0.9538 before threshold specialization.

![Research figure](figures/mlp_roc_curve.png)

Fig. 8. Approach 2 PyTorch held-out ROC profile achieving 99.73% Area Under Curve alongside balanced minority separation.

![Research figure](figures/mlp_confusion_matrix.png)

Fig. 9. Approach 2 baseline MLP confusion matrix at default 0.50 operating threshold (TN = 628, FP = 7, FN = 1, TP = 39).

## V. APPROACHES 3 & 4: AGENTIC AI & DECISION INTELLIGENCE

## A. Approach 3: Four-Stage Pipeline & Seven-Tool Forensic Orchestrator

Approach 3 combines a four-stage pipeline and a bounded investigation orchestrator. The trace separates input checks, model scores, rule flags and final narrative. It is an inspectable software workflow, not an independent fraud investigator or a demonstration of regulatory compliance.

1) Stage 1 — Ingestion & Economic Profiler Agent: Computes claim-to-income multipliers, triggering elevated warning flags at ≥ 12.5% and extreme anomalies at ≥ 20.0% of subscriber income.

2) Stage 2 — Clinical & Cohort Concordance Agent: Audits patient age-to-specialty plausibility (e.g., Pediatrics billing for ages ≥ 19), upcoding on Routine visits (≥ $6,500), and split Emergency claims (< $200).

3) Stage 3 — Dual-Paradigm Consensus & KNN Precedent Retrieval: Executes five Classical ML models alongside three PyTorch checkpoints on the 28-feature intake contract and retrieves the K = 5 most similar historical claims from the training-only claim bank via L2-normalized cosine similarity:

| sim(x*, x(k)) = (z(x*)T z(x(k))) / (||z(x*)||2 ||z(x(k))||2) | (5) |
| --- | --- |

4) Stage 4 — Evidence-Separated Forensic SIU Disposition: Enforces strict quantitative grounding—synthesizing only tool-emitted probabilities, empirical neighbor fraud rate (fKNN), and rule counts into APPROVED, FLAGGED_FOR_INVESTIGATION, or ESCALATED_TO_SIU.

TABLE VI. APPROACH 3 SEVEN-TOOL INVESTIGATION ORCHESTRATOR CONTRACTS

| Tool Identifier | Execution Scope | Output Signal | Governance Role |
| --- | --- | --- | --- |
| get_claim_details | Payload & schema check | Income-to-bill ratio | Pre-screening gate |
| run_ml_predictions | 5 Intake-28 classifiers | Ensemble P(fraud) | High-precision Tier 1 |
| run_dl_predictions | MLP / ResMLP / 1D-CNN | PyTorch logit prob. | Structural check |
| run_fraud_rules | Deterministic clinical book | Triggered flag codes | Medical necessity |
| find_similar_claims | Train-only KNN (K=5) | Peer fraud rate | Precedent grounding |
| compare_models | Cross-approach spread | ML vs DL delta | Disagreement alert |
| get_explanations | Centroid deviation φj | Top risk drivers | Audit rationale |

The local rule tool flags amount-to-income patterns, unusual age-specialty combinations, high routine bills, paper submissions and other coded thresholds. These rules are student heuristics for demonstration. They have not been reviewed as payer policy or clinical standards. Their trigger list is shown with model outputs so a reviewer can inspect disagreements; a rule flag alone cannot establish fraud.

| Srule = min(0.05 + 0.28NHIGH + 0.14NMED, 0.96) | (6) |
| --- | --- |

After compare_models the orchestrator reflects on its own evidence. When the fused score lies between 35% and 65%, any two signals disagree, or the signal spread reaches 40 points, it plans one extra tool, counterfactual_amount_check: the claim amount is replaced by the training-only median for the same specialty and claim type and the 28-feature intake trees are re-scored. A drop below 50% marks the case as amount-driven. The deep-dive changes the recommended review route (routine, manual or SIU) but never the fused score, so the benchmark numbers in Section VI are unaffected. Signals that could not be measured in a run are removed from the weighted fusion and the remaining weights are rescaled, instead of being replaced by a 50% placeholder.

## B. Approach 4: Tier-2 Circuit-Breaker LLM Decision Engine & XAI

The decision layer sends only de-identified intake fields, the measured model scores and the top XAI factors to one OpenAI-compatible chat endpoint (OpenRouter free models, Groq, Gemini or Fireworks). Each request allows 25 s per socket and 45 s in total; an HTTP 429 or rejected key moves to at most three pool keys. The reply must parse into a fixed JSON schema with a known verdict and a confidence in [0, 1]; otherwise the deterministic rules answer and the response records the reason.

For local explanation, grouped training-mean replacement compares actual model predictions with perturbed inputs. Effects need not add to the original score and are not causal or exact SHAP. The earlier directional formulation used the reference μj:

| φj(x*) = (x*j − μj) · wj | (7) |
| --- | --- |

Positive and negative local bars describe the implemented attribution method relative to a chosen reference. They are not clinical causes. Exact SHAP claims require an actual explainer and method-specific additivity checks; directional approximations must retain their own label. The decision layer consumes these signals with model scores and heuristic flags. Provider failures fall back locally, and the returned engine name discloses which path actually ran.

![Research figure](figures/multi_model_roc.png)

Fig. 10. Held-out test Receiver Operating Characteristic (ROC) curves comparing Approach 1 classifiers (N = 675).

![Research figure](figures/multi_model_pr.png)

Fig. 11. Precision-Recall (PR) curves under 6.0% empirical fraud prevalence. Tree ensembles sustain near-unit Average Precision.

## VI. EMPIRICAL EVALUATION ACROSS PARADIGMS

## A. Classical Tree Ensembles vs Tabular Deep Learning

Tables III and V report saved model artifacts at their stated operating policies. The historical shared multi-regime experiment uses validation-selected thresholds and is presented separately in Tables IX and X. These evaluations are retrospective internal results. Architecture variants, thresholds and saved checkpoints differ, so they must not be merged into one unlabeled ranking.

The supervised tree comparators obtain strong scores within the supplied workbook. This indicates learnable tabular patterns, not proof that the system detects phantom services, collusion or unnecessary treatment. Interactive HTTP timing includes preprocessing, explanation, persistence and possible network work. Batch-amortized inference timing must not be advertised as an end-to-end response guarantee.

TABLE VII. SHARED RETROSPECTIVE BASELINE TEST AT VALIDATION F1 THRESHOLDS

| Model | Family | F1 | ROC AUC | AP | Policy |
| --- | --- | --- | --- | --- | --- |
| LogisticRegression | ML | 0.7835 | 0.9950 | 0.9186 | Val F1 |
| RandomForest | ML | 0.9750 | 1.0000 | 0.9994 | Val F1 |
| XGBoost | ML | 0.9877 | 1.0000 | 1.0000 | Val F1 |
| SVM | ML | 0.8974 | 0.9955 | 0.9252 | Val F1 |
| GradientBoosting | ML | 0.9873 | 0.9847 | 0.9765 | Val F1 |
| MLP | DL | 0.9136 | 0.9973 | 0.9538 | Val F1 |
| ResidualMLP | DL | 0.9286 | 0.9975 | 0.9567 | Val F1 |
| CNN1D | DL | 0.9268 | 0.9992 | 0.9882 | Val F1 |

![Research figure](figures/cm_XGBoost.png)

Fig. 12. Held-out confusion matrix for XGBoost (TN = 634, FP = 1, FN = 0, TP = 40; zero undetected test fraud cases).

![Research figure](figures/model_comparison_prauc.png)

Fig. 13. Precision-Recall AUC comparison confirming tight discrimination by boosted and bagged trees over minority fraud cohorts.

![Research figure](figures/model_comparison_roc.png)

Fig. 14. ROC-AUC comparative bar chart across classical ML and tabular neural learners.

![Research figure](figures/calibration_curves.png)

Fig. 15. Probability reliability curves for inspecting alignment between predicted fraud probabilities and empirical risk frequencies.

![Research figure](figures/error_analysis_fp_fn.png)

Fig. 16. Diagnostic error profile balancing False Positives (analyst workload) against False Negatives (unrecovered payout leakage).

## B. Four-Paradigm Indian Demonstration Cohort & Bill Verification (50 Cases)

A separate 50-case supplementary cohort combines workbook-derived values with synthetic Indian hospital metadata and generated bills. Hospital names and patient personas are demonstration content, not claims of hospital participation. Neither this cohort nor the balanced core 100 is an independent clinical dataset. Their role is to exercise parsing, PDF download, orchestration and audit behavior.

Earlier supplementary cohort summaries reported perfect internal rule-orchestration screening. These numbers do not establish generalization: source rows can overlap earlier training data, synthetic metadata can align with the rulebook and historical retrieval previously indexed the full workbook. The current validation report records actual scores and failures with a train-only retrieval bank. Decision triage is evaluated as a referral policy, not as a calibrated binary classifier.

![Research figure](figures/four_paradigm_radar_comparison.png)

Fig. 17. Multi-axis comparative radar chart contrasting Classical ML, Tabular DL, Agentic AI, and LLM Adjudication.

![Research figure](figures/specialty_vs_claim_type_fraud_heatmap.png)

Fig. 18. Empirical fraud prevalence heatmap cross-tabulating clinical provider specialty against admission modality.

TABLE VIII. CURRENT BALANCED 100-CASE EXECUTION SAMPLE (DEMONSTRATION ONLY)

| Model | N | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| XGBoost | 100 | 1.0000 | 1.0000 | 1.0000 |
| CNN1D | 100 | 0.9804 | 1.0000 | 0.9901 |
| AgentK | 100 | 1.0000 | 1.0000 | 1.0000 |
| DecisionRules | 100 | 0.7812 | 1.0000 | 0.8772 |

## C. End-to-End Forensic Walkthrough & XAI Audit Trace

For a viva walkthrough, compare one ordinary claim and one high-value or unusual claim. Inspect the actual model probabilities, the explanation method, each triggered rule and the final provider label. An approval is a demonstration triage suggestion, not payment authorization. A synthetic statement matching its source claim proves generated-document consistency only. The original archived examples below are illustrative snapshots rather than current cloud-call evidence.

## VII. FOUR-REGIME ABLATIONS, THREAT MODEL & PORTAL

## A. 28-Feature Intake Ablation & Four-Regime Stress Matrix

Because upstream cohort Cluster assignments are often absent when claims enter live hospital intake gateways, we evaluate all classical ML and deep neural architectures systematically across four unified benchmark contracts (validation-tuned thresholds): (1) Baseline (29 features), (2) Intake (28 features excluding Cluster), (3) No-Amount (27 features blinding ClaimAmount), and (4) Temporal (28-feature chronological train/test ordering).

Tables IX and X show the stored four-regime experiment at validation-tuned thresholds. Removing Cluster leaves the tree models strong on this workbook; removing amount substantially reduces performance. This is a sensitivity result, not a causal intervention. Later-date evaluation probes one temporal partition of the same source and does not establish transfer across insurers, hospitals or future fraud mechanisms.

TABLE IX. SHARED RETROSPECTIVE INTAKE TEST AT VALIDATION F1 THRESHOLDS

| Model Architecture | Family | Test Acc | Test F1 | ROCAUC | PRAUC |
| --- | --- | --- | --- | --- | --- |
| LogisticRegression | ML | 0.9600 | 0.7327 | 0.9887 | 0.8525 |
| RandomForest | ML | 0.9985 | 0.9873 | 1.0000 | 1.0000 |
| XGBoost | ML | 0.9985 | 0.9877 | 1.0000 | 1.0000 |
| SVM | ML | 0.9719 | 0.7711 | 0.9878 | 0.8181 |
| GradientBoosting | ML | 0.9985 | 0.9873 | 0.9847 | 0.9765 |
| MLP | DL | 0.9763 | 0.8222 | 0.9913 | 0.8866 |
| ResidualMLP | DL | 0.9778 | 0.8315 | 0.9902 | 0.8765 |
| CNN1D | DL | 0.9867 | 0.8767 | 0.9975 | 0.9667 |

TABLE X. FOUR-REGIME GENERALIZATION MATRIX: F1 / PR-AUC (VALIDATION-TUNED TEST)

| Architecture | Baseline (29f) | Intake (28f) | No-Amount (27f) | Temporal (28f) |
| --- | --- | --- | --- | --- |
| XGBoost | 0.9877 / 1.0000 | 0.9877 / 1.0000 | 0.3524 / 0.2128 | 1.0000 / 1.0000 |
| RandomForest | 0.9750 / 0.9994 | 0.9873 / 1.0000 | 0.3636 / 0.2066 | 1.0000 / 1.0000 |
| GradientBoosting | 0.9873 / 0.9765 | 0.9873 / 0.9765 | 0.3636 / 0.2404 | 1.0000 / 1.0000 |
| CNN1D | 0.9268 / 0.9882 | 0.8767 / 0.9667 | 0.2788 / 0.2287 | 0.8108 / 0.9172 |
| ResidualMLP | 0.9286 / 0.9567 | 0.8315 / 0.8765 | 0.3438 / 0.2246 | 0.7229 / 0.7979 |
| MLP | 0.9136 / 0.9538 | 0.8222 / 0.8866 | 0.3077 / 0.2303 | 0.6957 / 0.8581 |

![Research figure](figures/latency_vs_performance.png)

Fig. 19. Single-claim inference latency (ms) against Test F1 across classical ML and PyTorch neural models; marker radius scales with memory footprint.

![Research figure](figures/feature_importance_XGBoost.png)

Fig. 20. Top XGBoost gain attributions highlighting billing magnitude, subscriber income, cohort cluster, and encounter modality.

![Research figure](figures/feature_importance_RandomForest.png)

Fig. 21. Permutation & Gini impurity importance ranking for Random Forest confirming consistent top risk predictors.

![Research figure](figures/model_comparison_f1.png)

Fig. 22. Comparative Validation vs Held-Out Test F1 score bar chart quantifying generalization margins across classical and neural learners.

![Research figure](figures/feature_importance_GradientBoosting.png)

Fig. 23. Histogram & Gradient Boosting split importance scores across billing, income, and clinical predictors.

![Research figure](figures/feature_importance_DenseMLP.png)

Fig. 24. Saliency-derived neural feature attribution rankings for tabular DenseMLP, showing broader variance across continuous splits.

## B. Demonstration Triage Counts Across 150 Demonstration Bills

The database contains a core demonstration cohort and a supplementary synthetic-metadata cohort, each with generated bills. Completion, classification and triage are different quantities. A completed request may make a wrong prediction, and a review referral is not a finding of fraud. The archive counts below are descriptive demonstration history. Earlier claims of an unmeasured fraction SIU savings, zero missed fraud in deployment or prevented payouts lack an independent operational baseline and are withdrawn.

TABLE XI. ARCHIVED DEMONSTRATION TRIAGE COUNTS (NO SAVINGS ESTIMATE)

| Verdict Tier | Core 100 Cohort | Indian 50 Cohort | Operational Protocol |
| --- | --- | --- | --- |
| APPROVED | 37 claims | 21 claims | Automated clearing |
| FLAGGED / AUDIT | 14 claims | 6 claims | Secondary desk audit |
| ESCALATED TO SIU | 49 claims | 23 claims | SIU subpoena & review |

## C. Adversarial Threat Model & Proposed Security Controls

A future operational system would need stronger adversarial controls for bill splitting, provider impersonation, prompt injection, account abuse and audit modification. The local prototype demonstrates input validation, bounded tool execution, secret isolation and password hashing. These controls have not undergone an independent penetration test or clinical risk assessment. Uploaded text remains untrusted evidence.

## D. Unified Portal Architecture, Authentication & Model Q&A

The primary local portal presents all four workspaces in one place. A secondary React, Express and FastAPI stack remains available. Actual health and browser results are recorded in the verification report rather than inferred from a successful build. Model selection, synthetic bills, explanation displays and provider provenance support a reproducible faculty demonstration.

TABLE XII. UNIFIED PORTAL WORKSPACES & PRODUCTION API SURFACE (PORT 8001)

| Workspace / Route | Core Responsibility | Models / Engine | Persistence / Output |
| --- | --- | --- | --- |
| /api/evaluate | Live 29f & Intake-28 scoring | Approaches 1–4 | SQLite + XAI dossier |
| /api/agentic/investigate | 7-Tool orchestration | Train-only KNN + Rules | Stepwise trace & report |
| /api/ablation/matrix | 4-Regime stress explorer | 32 evaluated rows | metrics.csv + predictions |
| /api/chat/all-models | Multi-model Q&A hub | All 4 approaches | User session logs |

## E. Regulatory Governance, Validity Limits & Dual-Stack Specification

No measured financial savings are claimed. The workbook does not document currency, actual reimbursements, investigator effort or confirmed loss recovery. Multiplying flagged amounts by an assumed investigation cost would be a hypothetical calculation rather than a project result. A prospective study would require independently adjudicated outcomes, reviewer time measurements and an explicit operational comparator.

Sensitive information should be minimized before any real deployment. This local demonstration excludes high-cardinality identifiers from prediction tensors and uses synthetic bill metadata. No legal or privacy compliance certification is claimed. Triage suggestions require human review, and provider telemetry records whether narration was live or local fallback.

TABLE XIII. LOCAL DEMONSTRATION ARCHITECTURE

| Layer / Service | Unified Research Portal | Enterprise 3-Tier Stack | Responsibility |
| --- | --- | --- | --- |
| Web UI | Vanilla ES6 + 4 Workspaces | React 19 + Vite (5173) | Clinical UI & XAI charts |
| API Gateway | FastAPI Unified (8001) | Express TypeScript (3000) | Auth, validation & routing |
| ML / DL / AI | In-process App. 1–4 + KNN | FastAPI PyTorch (8000) | Scoring & 7-tool trace |
| Storage | SQLite claims_decision.db | SQLite / Service Ledger | Audits & chat logs |

## VIII. CONCLUSION AND FUTURE WORK

This study delivers a local student benchmark connecting model scores with visible evidence and audit records. It compares classical and neural models on internal partitions, demonstrates bounded investigation tools and records decision-provider provenance. The software supports examination and reproduction while retaining important limitations:

1) Tree ensembles perform strongly within the internal workbook. The reported ranking depends on the specific checkpoint, feature contract and operating threshold. This does not establish external fraud-detection performance.

2) Intake and amount ablations expose sensitivity to feature availability. Chronological scores describe one source window. The Autoencoder failure is retained as an instructive negative result rather than hidden.

3) Agentic and decision layers add inspectable tool traces and offline resilience. Demonstration completion is distinct from prediction accuracy. Independent clinical labels, external cohorts and blinded reviewer assessment remain necessary.

Future work should first establish dataset provenance, isolate external evaluation claims, test subgroup error rates and assess explanation quality with independent reviewers. Richer graph or multimodal models are research options only after these validation foundations are met.

## ACKNOWLEDGMENT

The authors list Prof. Ramesh Athe as faculty adviser as supplied in the project brief. Student and adviser review, authorship confirmation and genuine signatures remain required before formal submission. The manuscript does not assert clinical endorsement or fabricated historical work.

## REFERENCES

[1] H. He and E. A. Garcia, "Learning from imbalanced data," IEEE Trans. Knowl. Data Eng., vol. 21, no. 9, pp. 1263–1284, Sept. 2009.

[2] S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman, "Leakage in data mining: Formulation, detection, and avoidance," ACM Trans. Knowl. Discov. Data, vol. 6, no. 4, pp. 1–21, Dec. 2012.

[3] R. A. Bauder and T. M. Khoshgoftaar, "Detecting healthcare fraud and abuse: A review of machine learning approaches," IEEE Trans. Services Comput., vol. 11, no. 6, pp. 945–958, 2017.

[4] T. Saito and M. Rehmsmeier, "The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets," PLoS ONE, vol. 10, no. 3, p. e0118432, 2015.

[5] Y. Gorishniy, I. Rubachev, V. Khrulkov, and A. Babenko, "Revisiting deep learning models for tabular data," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 34, 2021, pp. 18932–18943.

[6] L. Grinsztajn, E. Oyallon, and G. Varoquaux, "Why do tree-based models still outperform deep learning on typical tabular data?," in Proc. NeurIPS Datasets Benchmarks Track, vol. 35, 2022.

[7] S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in Proc. Adv. Neural Inf. Process. Syst. (NIPS), 2017, pp. 4765–4774.

[8] J. M. Johnson and T. M. Khoshgoftaar, "Survey on deep learning with class imbalance," J. Big Data, vol. 6, no. 1, pp. 1–54, Dec. 2019.

[9] L. Breiman, "Random forests," Mach. Learn., vol. 45, no. 1, pp. 5–32, Oct. 2001.

[10] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," in Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discov. Data Min., 2016, pp. 785–794.

[11] G. Ke et al., "LightGBM: A highly efficient gradient boosting decision tree," in Proc. Adv. Neural Inf. Process. Syst., 2017, pp. 3146–3154.

[12] C. Cortes and V. Vapnik, "Support-vector networks," Mach. Learn., vol. 20, no. 3, pp. 273–297, 1995.

[13] J. Platt, "Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods," Adv. Large Margin Classifiers, pp. 61–74, 1999.

[14] X. Huang et al., "TabTransformer: Tabular data modeling using contextual embeddings," arXiv:2012.06678, 2020.

[15] A. Paszke et al., "PyTorch: An imperative style, high-performance deep learning library," in Proc. NeurIPS, 2019, pp. 8024–8035.

[16] F. Pedregosa et al., "Scikit-learn: Machine learning in Python," J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.

[17] S. Yao et al., "ReAct: Synergizing reasoning and acting in language models," in Proc. Int. Conf. Learn. Represent. (ICLR), 2023.

[18] T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollar, "Focal loss for dense object detection," in Proc. IEEE Int. Conf. Comput. Vis. (ICCV), 2017, pp. 2980–2988.

[19] G. King and L. Zeng, "Logistic regression in rare events data," Political Analysis, vol. 9, no. 2, pp. 137–163, 2001.

[20] N. V. Chawla, K. W. Bowyer, L. O. Hall, and W. P. Kegelmeyer, "SMOTE: Synthetic minority over-sampling technique," J. Artif. Intell. Res., vol. 16, pp. 321–357, 2002.
