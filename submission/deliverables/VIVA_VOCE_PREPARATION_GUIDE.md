# Viva Voce Preparation Guide

Evidence review: 4 December 2026. Read the actual result JSON before quoting a new metric.

## 1 What problem does this project solve
It connects claim input, saved model inference, explanations and an auditable triage demonstration in one local interface. It does not establish real insurer deployment.

## 2 Why is accuracy misleading here
Only 6% of rows are fraud-labeled. Predicting all legitimate gives 94% accuracy and zero fraud recall.

## 3 Why report average precision
AP summarizes precision as recall grows and is informative for rare positives. It depends on prevalence and is not the same as trapezoidal PR area.

## 4 How is F1 calculated
F1 = 2TP/(2TP+FP+FN). It depends on the operating threshold and ignores true negatives.

## 5 What does ROC AUC measure
It measures positive-negative score ranking, with tie handling. It is threshold independent but does not directly specify review workload.

## 6 What is the positive loss weight
For the random training split it is 2961/189 = 15.6667. It upweights positive errors and is derived from training labels only.

## 7 Does class weighting calibrate probabilities
No. Better class sensitivity and probability calibration are different properties.

## 8 Why exclude ClaimStatus
A post-adjudication status can expose outcome information unavailable at intake. Excluding it reduces a known leakage risk.

## 9 Does removing status guarantee no leakage
No. Cluster construction, duplicate identities, retrieval-bank overlap and test reuse also require scrutiny.

## 10 What is the actual feature contract
The historical baseline has seven numeric columns and twenty-two one-hot columns, totaling 29. It uses year, month and weekday, without adding a new day feature.

## 11 How many raw fields are used
The implemented contract has 11 raw fields including one date field. The serialized preprocessor, rather than an assumed prompt count, is authoritative.

## 12 Why fit preprocessing on training rows only
Using test statistics leaks information about the evaluation distribution. Validation and test rows must use transform, not fit.

## 13 How are dates handled
Deterministic calendar expansion precedes training-only scaling. Chronological evaluation keeps whole dates together at split boundaries.

## 14 Why question Cluster
Its provenance and availability are undocumented, and 267 of 270 fraud labels occur in Cluster 1.

## 15 What does the intake ablation remove
Cluster is removed, leaving 28 encoded features on shared random row partitions.

## 16 What does the no-amount ablation test
It removes Cluster and ClaimAmount, leaving 27 features. The performance drop indicates predictive dependence, not causality.

## 17 What does chronological testing establish
It tests later dates within the same workbook. It does not establish transfer to new insurers or hospitals.

## 18 Why keep validation and test separate
Validation selects thresholds and neural checkpoints. Test data should only describe final performance.

## 19 Has the historical test remained untouched
No. Earlier project analyses inspected it, so results are retrospective internal comparisons.

## 20 How is a threshold selected
The shared historical experiment maximizes validation F1 over candidate thresholds, with documented tie resolution. It does not optimize on test F1.

## 21 Why do model tables have different F1 values
Checkpoint implementations, splits and default versus validation-selected thresholds can differ. Every table must label its operating policy.

## 22 What does Random Forest average
It averages predictions from bootstrap-trained decision trees using feature randomness to reduce correlation.

## 23 What makes XGBoost different
It adds regularized trees using gradient and Hessian information. Its result still depends on data and parameter choices.

## 24 What is the RBF kernel
K(x,x prime) = exp(-gamma times squared Euclidean distance). Scaling affects distances and therefore the decision boundary.

## 25 Is a sigmoid of an SVM margin Platt calibration
No. Platt calibration requires fitting sigmoid parameters using an appropriate calibration procedure.

## 26 Why include Logistic Regression
It supplies an interpretable linear baseline and helps assess whether nonlinear model complexity adds useful discrimination.

## 27 What does histogram boosting do
It bins continuous features to evaluate split candidates efficiently and builds additive trees.

## 28 Why include DenseMLP separately
The first workspace uses a scikit-learn dense reference. It must not be silently substituted for the PyTorch MLP checkpoint.

## 29 What is weighted binary cross entropy
It penalizes y log p and (1-y) log(1-p), multiplying positive contributions by a training-derived weight.

## 30 How do residual connections help
They add a shortcut to a learned transformation and can ease optimization, without guaranteeing better generalization.

## 31 What is questionable about CNN1D on encoded columns
Adjacent one-hot and numeric features have no established spatial neighborhood. Convolutional locality is an experimental assumption.

## 32 How does attention differ from convolution
Attention learns interactions across representations; convolution shares local filters over positions. Neither guarantees superior performance here.

## 33 Is this the exact published TabTransformer
It is a compact attention-based project comparator on the frozen numeric contract, not a full reproduction of the paper.

## 34 Why did the Autoencoder fail
Reconstruction error is weakly aligned with this fraud label. Normal-looking fraud can reconstruct well and unusual legitimate rows can reconstruct poorly.

## 35 What is its stored test result
Approximately F1 0.0299 and AP 0.0523 at its saved threshold, detecting one of forty fraud labels.

## 36 Can anomaly score be called fraud probability
No. Reconstruction error and a rescaled anomaly score are not calibrated supervised probabilities.

## 37 Why preserve a failed model
It provides honest negative evidence, exposes task mismatch and supports student reflection.

## 38 What is the agentic pipeline
A bounded sequence of ingestion, validation, scoring and explanation, with actual tool outputs recorded.

## 39 Does an audit trace prove independent AI reasoning
No. A deterministic pipeline can produce an audit trail. Each engine and tool must be named accurately.

## 40 Why restrict nearest-neighbor retrieval
A full-workbook bank can retrieve the evaluated row. Train-only retrieval prevents this direct held-out leakage route.

## 41 Does train-only retrieval make the core100 independent
No. Some balanced demonstration rows may themselves be training rows. The cohort is an execution sample.

## 42 What do the 100 cases establish
They exercise model paths, document generation, response schemas and persistence. They do not estimate natural-prevalence generalization.

## 43 Why balance the demonstration cohort
It gives enough positive and negative examples to exercise both paths. Its 50% prevalence differs from actual source prevalence.

## 44 Are the bills real hospital invoices
No. They are generated demonstration documents with synthetic clinical metadata and explicit markings.

## 45 Can this dataset prove phantom billing
No. Itemized services, longitudinal records and independently investigated outcomes are missing.

## 46 What does a bill consistency check prove
It checks agreement with supplied claim values, not clinical truth or real invoice authenticity.

## 47 How does provider fallback work
Network failure, rate limits or invalid responses trigger local deterministic support. The returned provenance identifies the engine used.

## 48 Does a configured API key prove a live call
No. Only actual successful request telemetry proves completion, and it still does not establish explanation quality.

## 49 How should decision confidence be interpreted
As provider self-report or heuristic score, not a calibrated clinical probability.

## 50 What prevents hallucination
Structured prompts, schema validation and evidence separation limit errors, but cannot guarantee factual correctness. Human review remains required.

## 51 What does an approval verdict mean
A demonstration triage suggestion. It is not insurer payment authorization or a legal finding.

## 52 How is decision performance compared
With an explicit referral mapping and retained verdict distribution. Policy triage is not silently equated to classifier probability quality.

## 53 What is permutation importance
The change in validation performance after shuffling a feature, which measures model reliance under that perturbation.

## 54 Are local bars always SHAP
No. The application must name whether it computed SHAP, perturbation effects or a directional approximation.

## 55 Do feature contributions establish causation
No. They describe a model and a reference, and correlated features complicate interpretation.

## 56 Why separate inference and HTTP latency
HTTP work includes preprocessing, explanation, persistence and possibly network calls. Batch time divided by rows measures amortized throughput.

## 57 Why store hashes and runtime versions
They improve traceability to the actual source and model artifacts. They do not authenticate clinical correctness.

## 58 Why distinguish Python 3.12 and 3.15
The archived training manifest records 3.12.14. Current inference can be tested under 3.15 without rewriting historical provenance.

## 59 What remains before real-world deployment
Independent data, clinical review, fairness assessment, privacy and security evaluation, representative load tests and institutional oversight.

## 60 Are project history and signatures verified
No historical hours or signatures are invented. The logbook labels the proposed schedule and leaves actual confirmation to the students and adviser.

## 61 What is the strongest defensible conclusion
The project provides a reproducible local comparison and audit workflow on an internal workbook, with clear model failures and limits.

## 62 What makes the major-project investigator agentic
It obtains real model evidence, checks it, conditionally plans candidate rechecks from uncertainty and rule signals, and verifies evidence references before human handoff. Its deterministic bounded planner is separate from the legacy chain and Agent K.

## 63 Does the new investigator use an LLM or reproduce ReAct
No. It is a deterministic model-tool planner with structured rationale. ReAct is related methodological context, not a claimed LLM implementation or reproduced experiment.

## 64 What bounds the new investigation
At most three model-tool calls, a twelve-second elapsed admission budget and five-second socket-I/O timeouts. These do not guarantee a hard real-time limit against hostile slow streaming.

## 65 What was independently checked in the major study
All 675 reused holdout cases, 275 displayed candidate rechecks and 24 excluded-metadata mutations. Full-precision scores match independent frozen-checkpoint arithmetic exactly. These are software checks on internal evidence.

## 66 What is the new referral workload
419 routine, 216 manual and 40 SIU reviews. Non-routine referral has TP40 FP216 FN0 TN419, precision 0.15625, recall 1.0 and F1 0.27027. This substantial false-referral workload is not improved classifier accuracy.

## 67 What does the browser evidence digest prove
It checks the original canonical payload bytes and parsed contents before displaying a result. It detects local corruption or accidental mixing, not server identity, clinical truth or policy entailment. It is not a digital signature.

## 68 What do TreeSHAP and empty empirical sets mean
Grouped raw-margin attributions reconstruct the model log-odds within declared rounding tolerance; they are not causal reasons. Empty sets remain empty and require manual review. Reused validation supplies no independent coverage guarantee.

## 69 How are unavailable or changed sources handled
Invalid critical evidence returns no score; revoked authentication or changed model lineage aborts. A failed optional counterfactual recheck remains unverified and produces a partial human-review result. Editing input clears stale output and late or tampered responses are rejected.

## Publication study questions — 4 December 2026

**What is the new research contribution?** A matched eight-policy workload comparison and a fifteen-family evidence-fault study with explicit stage eligibility. It is a reproducible methods analysis, not a new classifier or proof of SOTA.

**Why can a correct digest accompany false evidence?** A digest identifies content bytes. A source can create coherent false content and its matching digest. Equal-and-opposite attribution changes preserve the sum, and clause membership does not authenticate substituted text.

**What did removing components change?** On the reused test source, rules removal reduces legitimate-labelled referrals by 157; uncertainty removal by 41; cost-proxy removal by zero. The live routing policy is unchanged. Overlapping effects cannot be summed or generalized to external claims.

**Why count only seventeen optional-stage cases?** Only those clean cases plan rechecks. An unexecuted checker cannot claim to have rejected a fault it never encountered.

**What remains before publication?** The actual authors must confirm venue requirements, permissions, ethics, authorship, AI disclosure and final text. Independent adjudicated external claims and blinded clinical explanation assessment remain absent.
