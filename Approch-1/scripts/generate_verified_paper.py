"""Build the current PDF, LaTeX and editable Word paper from verified evidence.

The historical manuscript builder remains available for provenance. This version
uses one structured content source for every deliverable and never writes into
the immutable documentation tree.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
import shutil
from xml.sax.saxutils import escape

from reportlab.platypus import (BaseDocTemplate, Frame, FrameBreak, Image, KeepTogether,
                               NextPageTemplate, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.lib import colors

import generate_paper_pdf as layout

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "submission"
PAPER = ROOT / "Approch-1/paper"
TITLE = "Healthcare Claims Fraud Detection: A Verified Internal Benchmark and Auditable Review Workflow"
AUTHORS = "J. Ganesh, B. Varshith, M. Jagadeshwar"


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def content():
    audit = read("submission/results/research_verification.json")
    replay = read("submission/results/workbook_replay_current.json")
    training = read("submission/results/run_manifest.json")
    dataset = read("submission/results/dataset_audit.json")
    supplement=read('submission/results/research_audit.json')
    supplement_check=read('submission/results/research_supplement_verification.json')
    assert supplement_check['status']=='passed' and supplement['source_sha256']==audit['source_sha256']
    assert supplement_check['evidence']['research_audit.json']==hashlib.sha256((OUT/'results/research_audit.json').read_bytes()).hexdigest()
    modern_path=OUT/'results/modern_baseline.json'
    modern=read('submission/results/modern_baseline.json') if modern_path.exists() else None
    if modern:
        verified=read('submission/results/modern_verification.json')
        assert modern['status']=='completed' and verified['status']=='passed'
        assert modern['source_sha256']==audit['source_sha256']
        assert verified['result_sha256']==hashlib.sha256(modern_path.read_bytes()).hexdigest()
    assert audit["status"] == "passed" and audit["metric_rows_verified"] == 128
    assert audit["source_sha256"] == replay["workbook"]["sha256"] == training["source_sha256"]
    rows = audit["test_results"]
    get = lambda scenario, model: next(r for r in rows if r["scenario"] == scenario and r["model"] == model)
    chosen = get("intake", audit["selection"]["model"])
    legacy = {r["model"]: r for r in replay["metrics"]}
    blocks = []
    def p(text, kind="p"):
        blocks.append(dict(kind=kind, text=text))
    def h(text): p(text, "h1")
    def sub(text): p(text, "h2")
    def table(caption, headers, data, widths):
        blocks.append(dict(kind="table", caption=caption, headers=headers, rows=data, widths=widths))
    def fig(name, caption):
        blocks.append(dict(kind="figure", name=name, caption=caption))

    p("Abstract - We connect classical machine learning, compact tabular neural networks, bounded investigation tools "
      "and decision support in a local healthcare-claims prototype. A supplied workbook contains 4,500 claims and 270 "
      "fraud labels. We verify 32 model-regime checkpoints and 128 stored metric rows against source rows, train-only "
      "preprocessing and validation-selected thresholds. The validation-selected intake Random Forest attains "
      f"test F1 {chosen['f1']:.4f}, average precision {chosen['ap']:.4f} and recall {chosen['recall']:.3f} "
      f"({chosen['tp']}/{chosen['positives']} fraud labels), with {chosen['fp']} false positives. A separate replay "
      "of eleven legacy checkpoints retains the Autoencoder failure (F1 0.0299) and distinguishes score classification "
      "from review referrals. Historical test reuse, unverified clinical provenance and a single source workbook limit "
      "inference. A post-hoc depth-two amount/income rule matches all workbook labels, revealing a strong shortcut risk. "
      "The contribution is an auditable internal benchmark and reproducible engineering demonstration; "
      "external fraud-detection superiority and operational savings are not established." +
      (f" A supplementary three-seed TabM ensemble attains intake F1 {modern['results'][0]['seed_ensemble']['test']['f1']:.4f} "
       f"and chronological F1 {modern['results'][1]['seed_ensemble']['test']['f1']:.4f} under a fixed local training protocol."
       if modern else ''), "abstract")
    p("Index Terms - Healthcare claims, imbalanced classification, tabular learning, target leakage, reproducibility, human review.", "keywords")
    h("I. INTRODUCTION")
    p("Claim triage requires a useful ranking of suspicious records and an explicit account of the resulting review "
      "workload. A model that identifies more positive labels can also send more legitimate claims for investigation. "
      "For this workbook, an always-legitimate classifier achieves 94% accuracy while finding no fraud labels. "
      "Precision-recall measures therefore accompany confusion counts and ROC AUC [1].")
    p("We study three questions: how predictive performance changes when undocumented cohort information or claim "
      "amount is removed; how classical and compact neural models compare under shared partitions; and how deterministic "
      "review tools change referrals relative to a model score. These are internal research questions. The dataset lacks "
      "the independently adjudicated clinical records needed to establish real fraud, medical necessity or savings.")
    p("Our contributions are a checked feature and split contract, a replayable four-regime model comparison, and a "
      "review workflow that preserves model, rule and provider provenance. We report negative results and uncertainty "
      "rather than equating a completed demonstration with correct adjudication.")

    h("II. RELATED WORK AND COMPARISON SCOPE")
    p("Random forests [3] and XGBoost [4] supply strong nonlinear tabular baselines. Neural architectures require "
      "comparisons that control preprocessing, model selection and data access; architecture complexity alone does "
      "not establish better generalization [5]. The project's attention model is inspired by TabTransformer [6], but "
      "projects all encoded features rather than reproducing the original categorical-token design exactly.")
    if modern:
        p("TabPFN is a pretrained tabular foundation model evaluated on small-data tasks [8]. TabM studies parameter-efficient "
          "ensembling of MLPs [9]. We evaluate the authors' TabM implementation with train-only numerical embeddings, "
          "three fixed seeds and a CPU-constrained configuration in Section IV-D. TabPFN remains unmeasured here. "
          "This is a within-workbook comparison, not a reproduction of the original TabM benchmark or an external "
          "state-of-the-art performance claim.")
    else:
        p("TabPFN is a pretrained tabular foundation model evaluated on small-data tasks [8]. TabM studies parameter-efficient "
          "ensembling of MLPs [9]. Neither has been measured in the original shared experiment. Scores from different "
          "public benchmarks cannot be placed beside this workbook's F1 as a matched comparison.")
    p("ReAct motivates interleaving model reasoning and tools [7]. Here the measured investigator is a bounded local "
      "workflow; optional language models narrate aggregate evidence. A tool trace documents execution. It does not "
      "independently establish clinical reasoning or explainability correctness. Leakage prevention is an experimental "
      "requirement rather than a consequence of the chosen model family [2].")

    h("III. DATA AND EXPERIMENTAL PROTOCOL")
    sub("A. Source, labels and feature availability")
    p("The workbook has 4,230 Legitimate and 270 Fraud labels, 19 columns, no missing cells and no duplicate full rows. "
      f"Dates span {dataset['date_min']} to {dataset['date_max']}. Clinical origin, label adjudication, currency and "
      "redistribution rights are undocumented. We use 'fraud label' and 'dataset units'; hash agreement identifies the "
      "supplied file without authenticating its origin. Patient and provider identifiers are unique within this source, "
      "which also limits analysis of repeated-person or provider effects.")
    p("ClaimStatus is post-adjudication information and is excluded. ClaimID, PatientID, ProviderID, DiagnosisCode, "
      "ProcedureCode and ProviderLocation are excluded from model vectors. ClaimLegitimacy is used only as a training "
      "outcome or an evaluation label. Calendar year, month and weekday are deterministic expansions of ClaimDate. "
      "Numeric imputation and scaling and categorical imputation and one-hot encoding are fitted on training rows.")
    p("The baseline includes Cluster, whose construction and intake availability are unknown. Cluster 1 contains "
      "267 of 270 fraud labels. This association motivates a removal experiment; it does not by itself prove how the "
      "variable was created. The intake, no-amount and chronological regimes exclude Cluster.")
    p("An independently replayed post-hoc diagnostic fits a depth-two tree on ClaimAmount and PatientIncome "
      "using all 4,500 rows. It reproduces every observed label with PatientIncome <= 52,776.375 and "
      "ClaimAmount > 7,462.89990234375. This in-sample separation is not held-out rule performance or proof "
      "of synthetic origin. Near-perfect model scores can reflect recovery of this simple source-specific shortcut.")
    table("Table 1. Verified regimes and test populations", ["Regime", "Features", "Train/val/test", "Test fraud"],
          [[s.replace('_', ' '), str(get(s, 'RandomForest')['feature_count']),
            '/'.join(str(dataset['split_sizes'][s][k]) for k in ['train','val','test']),
            str(get(s, 'RandomForest')['positives'])] for s in ['baseline','intake','no_amount','temporal']], [62,37,110,42])
    sub("B. Partitions and model-selection policy")
    p("Baseline, intake and no-amount runs use identical stratified random partitions with seed 42: 70% training, "
      "15% validation and 15% test. The temporal run sorts by date and keeps an entire date on one side of each boundary. "
      f"Its cutoffs are {dataset['temporal_cutoffs'][0]} and {dataset['temporal_cutoffs'][1]}. Chronological testing "
      "addresses a later window within the same source and does not provide external validation.")
    p("The shared experiment evaluates five classical models and three PyTorch architectures in each regime. "
      "For every checkpoint, the operating threshold maximizes validation F1; equal maxima choose the larger threshold. "
      "Intake model selection ranks validation AP rounded to twelve decimals, then validation F1, then a declared model "
      "order. Test metrics do not select the deployment checkpoint. Earlier project analyses have already inspected the "
      "random test set, so all reported comparisons are retrospective. A validation-only rule cannot undo historical test reuse.")
    sub("C. Learners and fitting")
    p("The shared classical suite uses balanced Logistic Regression, a 300-tree balanced Random Forest, XGBoost "
      "with 100 trees, depth 6, learning rate 0.3 and a training-derived positive weight, an RBF SVM, and balanced "
      "histogram gradient boosting with 100 iterations. The shared SVM applies a sigmoid to its decision margin; "
      "this bounded score is not fitted probability calibration. The separate legacy SVC checkpoint uses predict_proba "
      "and must not be confused with this shared-experiment implementation.")
    p("The neural suite comprises an MLP, a residual MLP with two width-64 residual blocks, and a 1D CNN with "
      "two kernel-3 convolutions (8 and 16 channels) followed by a dense head. Weighted binary cross-entropy uses "
      "the negative-to-positive ratio from training labels. AdamW uses learning rate 0.001, weight decay 0.0001 and "
      "batch size 128. Training runs at most 100 epochs with patience 15; validation AP selects the saved state. "
      "Convolution assumes locality in the encoded feature order, although that order has no established clinical spatial meaning.")
    sub("D. Metrics and uncertainty")
    p("For binary predictions, precision = TP/(TP+FP), recall = TP/(TP+FN), and F1 = 2TP/(2TP+FP+FN). "
      "ROC AUC measures score ranking across classes; AP is stepwise average precision, not automatically trapezoidal "
      "area under a plotted precision-recall curve. We recompute AUC independently using tied score ranks and AP using "
      "precision at score-group endpoints. Exact two-sided binomial intervals describe recall uncertainty conditional "
      "on the observed labels. They do not include dataset provenance error or insurer-to-insurer variation.")

    h("IV. VERIFIED MODEL RESULTS")
    sub("A. Intake selection and held-out errors")
    lo, hi = chosen['recall_exact_95ci']
    p(f"The validation policy selects intake {chosen['model']} at threshold {chosen['threshold']:.6f}. "
      f"On {chosen['n']} test rows with {chosen['positives']} positive labels, it yields TP={chosen['tp']}, "
      f"FP={chosen['fp']}, FN={chosen['fn']} and TN={chosen['tn']}; precision is {chosen['precision']:.4f}, "
      f"recall {chosen['recall']:.4f}, F1 {chosen['f1']:.4f}, AP {chosen['ap']:.4f} and ROC AUC {chosen['roc_auc']:.4f}. "
      f"The exact recall interval is [{lo:.4f}, {hi:.4f}]. Perfect test AP is compatible with a false negative at the "
      "validation-chosen operating threshold, because ranking and thresholded classification answer different questions.")
    table("Table 2. Intake test at validation-selected thresholds", ["Model", "TP/FP/FN", "F1", "AP"],
          [[n, f"{get('intake',n)['tp']}/{get('intake',n)['fp']}/{get('intake',n)['fn']}",
            f"{get('intake',n)['f1']:.4f}", f"{get('intake',n)['ap']:.4f}"]
           for n in ['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','MLP','ResidualMLP','CNN1D']], [89,62,50,50])
    fig("verified_intake_pr.png", "Fig. 1. Intake precision-recall curves from saved test scores. The dashed line is the test prevalence, 40/675. AP in the legend uses stepwise average precision.")
    sub("B. Feature availability and chronological sensitivity")
    rf_no = get('no_amount','RandomForest')
    p(f"Removing both Cluster and ClaimAmount gives Random Forest F1 {rf_no['f1']:.4f} and AP {rf_no['ap']:.4f}. "
      "This is predictive sensitivity under a particular feature regime. It does not show that amount causes fraud. "
      "Models and thresholds are refitted within each regime, so the ablation estimates the performance attainable "
      "under the corresponding information restriction rather than a single-feature perturbation of one fixed model.")
    table("Table 3. Test F1 by regime, each at its own validation threshold", ["Model", "Base", "Intake", "No amount", "Temporal"],
          [[n]+[f"{get(s,n)['f1']:.4f}" for s in ['baseline','intake','no_amount','temporal']]
           for n in ['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','MLP','ResidualMLP','CNN1D']], [79,39,41,49,43])
    fig("verified_regime_f1.png", "Fig. 2. Paired feature-regime comparison for eight model families. Random regimes share rows; the temporal test has a different later population. Every bar uses its regime's validation threshold.")
    p("Strong temporal tree scores should be interpreted alongside the same-workbook sampling process and the "
      "small number of positive labels. Calendar separation alone cannot exclude common data-generation rules. "
      "External payer, hospital and time-window tests are needed before drawing a transportability conclusion.")
    sub("C. Legacy models and retained negative results")
    p("A separate current replay evaluates six scikit-learn/XGBoost models and five PyTorch checkpoints under the "
      "legacy 29-feature contract. They are different artifacts from the shared-regime suite. Supervised legacy rows "
      "use threshold 0.5; the Autoencoder uses its saved reconstruction cutoff. Its reconstruction error is an anomaly "
      "ranking score, not a calibrated fraud probability. The attention comparator is labelled TabTransformer in the "
      "software for continuity, with the implementation qualification in Section II.")
    table("Table 4. Current legacy replay on 675 rows", ["Model", "TP", "FP", "FN", "F1"],
          [[n, str(legacy[n]['confusion_matrix'][1][1]), str(legacy[n]['confusion_matrix'][0][1]),
            str(legacy[n]['confusion_matrix'][1][0]), f"{legacy[n]['f1']:.4f}"]
           for n in ['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP',
                     'MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder','AgentK','DecisionRules']], [99,32,32,32,56])
    p(f"The legacy Autoencoder detects one of forty positive labels and produces 26 false positives: F1 "
      f"{legacy['Autoencoder']['f1']:.4f}, AP {legacy['Autoencoder']['pr_auc']:.4f}. Reconstruction novelty is poorly "
      "aligned with the workbook labels in this experiment. This negative result is retained. Choosing a different "
      "threshold after inspecting test labels would invalidate the stated operating-policy comparison.")

    if modern:
        sub("D. Predeclared modern TabM comparison")
        p("The supplementary experiment uses tabm 0.0.3 and rtdl_num_embeddings 0.0.12 from hash-verified official "
          "packages. The intake and temporal partitions, source rows and feature information are identical to the "
          "shared comparison. Stored one-hot fields are inverted to categorical indices without refitting on test data. "
          "Six numerical fields use piecewise-linear embeddings with up to 16 training-quantile bins and dimension 8. "
          "TabM uses 16 efficient ensemble members, two width-128 blocks and dropout 0.1. The small configuration "
          "controls CPU cost and is not a full hyperparameter search over the published method.")
        p("Training seeds 42, 43 and 44 were declared before scoring test rows. AdamW uses learning rate 0.002 and "
          "weight decay 0.0003; the epoch cap, batch size and patience are 100, 128 and 15. Weighted BCE is averaged "
          "over independent member losses. Inference averages member probabilities, not logits. Validation AP selects "
          "the earliest best epoch. Every seed receives a validation-F1 threshold. The predeclared seed ensemble "
          "averages all three probabilities and selects its own threshold on the corresponding validation mean.")
        modern_rows=[]
        for result in modern['results']:
            for seed in result['seed_results']:
                m=seed['test']
                modern_rows.append([result['scenario'],f"TabM {seed['seed']}",f"{m['f1']:.4f}",f"{m['ap']:.4f}",f"{m['brier']:.4f}"])
            for label,m in [('TabM ensemble',result['seed_ensemble']['test']),('Random Forest',result['reference_random_forest'])]:
                modern_rows.append([result['scenario'],label,f"{m['f1']:.4f}",f"{m['ap']:.4f}",f"{m['brier']:.4f}"])
        table('Table 5. Matched internal modern-method comparison', ['Regime','Model / seed','F1','AP','Brier'],
              modern_rows,[43,85,41,41,41])
        for result in modern['results']:
            m=result['seed_ensemble']['test'];ref=result['reference_random_forest'];ci=result['paired_ensemble_minus_reference']['intervals']
            across=result['across_seed_test']['f1']
            signed=lambda x: '0.0000' if abs(x)<.00005 else f'{x:+.4f}'
            p(f"For {result['scenario']}, single-seed test F1 has mean {across['mean']:.4f} and sample SD "
              f"{across['sample_sd']:.4f}. The seed ensemble has TP={m['tp']}, FP={m['fp']}, FN={m['fn']} and "
              f"TN={m['tn']}. Its F1 difference from the same-regime Random Forest is {m['f1']-ref['f1']:+.4f}; "
              f"the paired stratified 95% bootstrap interval is [{signed(ci['delta_f1'][0])}, {signed(ci['delta_f1'][1])}]. "
              f"The AP difference is {signed(m['ap']-ref['ap'])}, interval [{signed(ci['delta_ap'][0])}, {signed(ci['delta_ap'][1])}].")
        p("The 1,000 paired bootstrap replicates hold class counts, fitted models and thresholds fixed. They "
          "describe conditional test-sampling uncertainty, not variability from retraining or deployment elsewhere. "
          "Brier scores summarize squared probability error; low Brier or ECE values do not establish external "
          "calibration. No new checkpoint replaces the deployed Random Forest based on these reused test outcomes. "
          "All six checkpoints, seed histories, protocol and independent replay report accompany the submission.")

    sub("E. Supplementary repeated cross-validation")
    cv=supplement['cross_validation']
    cv_rf=lambda name: next(r for r in cv['summary'] if r['feature_set']==name and r['model']=='RandomForest')
    cv_rule=next(r for r in cv['summary'] if r['feature_set']=='shortcut_rule')
    p("A supplementary five-times-five stratified CV experiment fits 17 configurations per outer fold (425 "
      "in-memory fits). Within each outer training partition, 80% fits the model and 20% selects its threshold "
      "and isotonic mapping; the outer test fold is excluded. This uses new classical configurations, not the "
      "frozen checkpoints or an equal-budget comparison with TabM. "
      f"RandomForest mean AP is {cv_rf('intake')['ap']['mean']:.4f} for intake, "
      f"{cv_rf('no_amount')['ap']['mean']:.4f} without amount, {cv_rf('no_income')['ap']['mean']:.4f} without income, "
      f"and {cv_rf('no_amount_no_income')['ap']['mean']:.4f} without both. The two-field depth-two comparator has "
      f"mean AP {cv_rule['ap']['mean']:.4f}. Fold records, corrected intervals and all configurations appear in "
      "RESEARCH_AUDIT.md. Cost reductions there are assumption-based simulations, conformal-style coverage is "
      "empirical after validation reuse, and subgroup gaps do not certify fairness.")

    h("V. AUDITABLE REVIEW WORKFLOW")
    sub("A. Service boundaries and evidence flow")
    p("The combined FastAPI portal on localhost:8001 runs the classical models, legacy neural models and Agent K "
      "tools. A separate React interface on :5173 calls the Express gateway on :3000; checkpoint inference is served "
      "by the ML service on :8000. The standalone agentic service runs on :8020, while the submission laboratory "
      "runs on :8080. These entry points preserve distinct model families and execution paths rather than assuming "
      "one monolithic estimator. The student launcher starts the combined portal; it prints optional stack commands.")
    p("Agent K validates inputs, runs intake ML and DL scores, evaluates screening rules, retrieves five nearest "
      "training cases and compares signals. A conditional amount counterfactual adds a bounded investigation step. "
      "The replay verifies that retrieval rows equal the training partition. Input labels and identifiers are excluded "
      "from prediction vectors. A review route and tool statuses remain available when cloud narration is unavailable.")
    p("Optional cloud providers receive aggregate evidence and return typed narration or decision support. The "
      "stored audit distinguishes local policy, provider attempts and live output. Archived cloud telemetry records "
      "availability at its original run date; it was not re-executed for this offline research audit. An HTTP 200 or "
      "schema-valid response does not measure explanation truth, clinical quality or fraud-detection accuracy.")
    sub("B. Score decisions versus review workload")
    matrix = replay['review_handoff']['referral_matrix']
    routes = replay['review_handoff']['routes']
    p("The Agent K score detects all 40 fraud labels with two false positives in the legacy replay. Its broader "
      "review policy adds referrals for uncertainty and rule evidence. Combining that policy with local Decision "
      f"Rules refers {sum(matrix[0][1:])+matrix[1][1]} claims: TP={matrix[1][1]}, FP={matrix[0][1]}, "
      f"FN={matrix[1][0]} and TN={matrix[0][0]}. Referral F1 is "
      f"{2*matrix[1][1]/(2*matrix[1][1]+matrix[0][1]+matrix[1][0]):.4f}. "
      "This high-recall policy has substantially greater review volume than the selected classifier. It should not "
      "be presented as a higher-precision fraud detector.")
    p(f"The handoff assigns {routes['MANUAL_REVIEW']} claims to manual review and {routes['ESCALATE_TO_SIU']} "
      "to the SIU queue. Four and 36 fraud labels occur in those queues respectively. No investigator-time, payer-loss "
      "or prevented-payment baseline is available, so no workload savings or financial return is estimated. Generated "
      "bills and balanced demonstration cohorts exercise parsing and persistence; they are not independent clinical cohorts.")
    sub("C. Timing and failure handling")
    p(f"The full local held-out replay records median {replay['runtime_ms']['p50']:.1f} ms and p95 "
      f"{replay['runtime_ms']['p95']:.1f} ms per claim in the verification session. These elapsed times include the "
      "local tool pipeline and were measured while other verification jobs shared the workstation. They are not an "
      "isolated capacity benchmark or a cloud-latency measurement. Checkpoint forward time, end-to-end HTTP time and "
      "external provider time must be measured separately before operational capacity planning.")
    p("Malformed non-finite numeric requests are rejected at the API boundary. The submission service now removes "
      "raw rejected input from validation errors, preventing NaN or Infinity from causing JSON-response serialization "
      "failures. The regression requires HTTP 422 for each non-finite token and checks that the response does not echo "
      "claim values. This is a focused software correction, not an independent penetration test.")

    h("VI. REPRODUCIBILITY AND VALIDITY")
    sub("A. Evidence lineage and artifact checks")
    p(f"The audit verifies {audit['checkpoints_verified']} shared checkpoints and {audit['metric_rows_verified']} "
      "metric rows. For each regime it checks source-row coverage, split disjointness, labels, serialized feature "
      "selection, saved arrays and agreement with a fresh training-only preprocessing fit. Checkpoint scores reproduce "
      "saved predictions within an absolute tolerance of 0.000002. Thresholds are reconstructed from validation "
      "scores. AUC and AP receive independent numerical checks. No checkpoint is retrained or modified by the audit.")
    if modern:
        p("A separate verification replays six new TabM checkpoints, reconstructs train-only embedding bins and "
          "validation thresholds, and reproduces sixteen validation/test result rows including the seed ensembles. "
          "The supplementary training script preserves all existing models. Its configuration and package versions "
          "are recorded separately from the historical shared training manifest.")
    p(f"Historical shared training records Python {training['python']} and timestamp {training['generated_utc'][:10]}. "
      f"Current verification uses Python {audit['runtime']['python']}, pandas {audit['runtime']['packages']['pandas']} "
      f"and PyTorch {audit['runtime']['packages']['torch']}. These are different observations; historical runtime "
      "versions are retained. Full package versions, source SHA-256 and checkpoint hashes are in research_verification.json "
      "and run_manifest.json. The supplied workbook hash is " + audit['source_sha256'] + ".")
    p("Primary commands are python submission/scripts/audit_research_results.py and python "
      "Approch-1/scripts/cross_paradigm_validation.py --heldout-report submission/results/workbook_replay_current.json. "
      "The submission guide records the API, browser, documentation, build and security checks. The public archive "
      "retains aggregate evidence and source while excluding local credentials, accounts, raw claims and row-level "
      "derivatives. Exact reproduction requires the authorized workbook separately and regeneration of local arrays.")
    sub("B. Threats to validity")
    p("The main threats are the post-hoc two-field label separation, unknown clinical label provenance, unverified Cluster construction, one data source, "
      "historically reused test outcomes and only 40 positive labels in the random test partition. The estimates "
      "condition on these labels. Unmeasured errors in the source process can dominate the reported sampling interval. "
      "The record-level random split cannot establish generalization to new institutions or coding practices.")
    p("Neither score confidence nor provider self-report establishes calibrated probability. Counterfactual amount "
      "changes measure model response to an input perturbation, not causal effects. Demographic and income inputs "
      "require subgroup error and fairness assessment before a real pilot. Synthetic bill content cannot verify "
      "the underlying encounter. No clinical safety, legal-compliance or production-security certification is claimed.")
    sub("C. Matched modern-baseline study")
    p("A follow-up should lock an external, independently labelled cohort before model development. Compare "
      "TabPFN [8], TabM [9], strong gradient-boosted trees and the selected intake baseline on identical information, "
      "row partitions and tuning budgets. Report pretraining/data-access assumptions, multiple training seeds, "
      "AP, calibration, recall at an agreed referral budget and paired uncertainty for model differences. Temporal "
      "and institution-held-out evaluations should keep all records from a person or provider within one partition "
      "where repeated identities are available. Independent blinded reviewers should measure yield and resolution time.")
    h("VII. CONCLUSION")
    p("The project supplies a reproducible local comparison with checked feature boundaries and visible review "
      "provenance. Perfect in-sample separation by a two-field rule limits the meaning of the high internal scores. "
      "The selected intake forest has strong internal ranking and one missed positive label; the failed "
      "Autoencoder and high-referral policy illustrate why model discrimination, anomaly detection and review routing "
      "must be evaluated separately. The evidence supports an academic engineering submission and an external-validation "
      "plan. It does not establish superiority over modern tabular baselines or deployment effectiveness.")
    h("ACKNOWLEDGMENT")
    p("Prepared for B.Tech Data Science and Artificial Intelligence Mini-Project 2 at IIIT Dharwad, with faculty adviser Prof. Ramesh Athe.")
    h("REFERENCES")
    refs = [
        '[1] T. Saito and M. Rehmsmeier, "The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets," PLoS ONE, 10(3), e0118432, 2015. doi:10.1371/journal.pone.0118432.',
        '[2] S. Kaufman, S. Rosset, C. Perlich and O. Stitelman, "Leakage in data mining: Formulation, detection, and avoidance," ACM TKDD, 6(4), Article 15, 2012. doi:10.1145/2382577.2382579.',
        '[3] L. Breiman, "Random forests," Machine Learning, 45, pp. 5-32, 2001. doi:10.1023/A:1010933404324.',
        '[4] T. Chen and C. Guestrin, "XGBoost: A scalable tree boosting system," KDD, pp. 785-794, 2016. doi:10.1145/2939672.2939785.',
        '[5] Y. Gorishniy, I. Rubachev, V. Khrulkov and A. Babenko, "Revisiting deep learning models for tabular data," NeurIPS, 2021. https://arxiv.org/abs/2106.11959.',
        '[6] X. Huang et al., "TabTransformer: Tabular data modeling using contextual embeddings," arXiv:2012.06678, 2020. https://arxiv.org/abs/2012.06678.',
        '[7] S. Yao et al., "ReAct: Synergizing reasoning and acting in language models," ICLR, 2023. https://arxiv.org/abs/2210.03629.',
        '[8] N. Hollmann et al., "Accurate predictions on small data with a tabular foundation model," Nature, 637, pp. 319-326, 2025. doi:10.1038/s41586-024-08328-6.',
        '[9] Y. Gorishniy, A. Kotelnikov and A. Babenko, "TabM: Advancing tabular deep learning with parameter-efficient ensembling," ICLR, 2025. https://arxiv.org/abs/2410.24210.',
    ]
    for ref in refs: p(ref, "ref")
    return blocks


def write_word(blocks):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    d = Document()
    section = d.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(.8)
    section.left_margin = section.right_margin = Inches(.85)
    for name in ['Normal','Title','Heading 1','Heading 2','Caption']:
        st = d.styles[name]
        st.font.name = 'Times New Roman'
        fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
        for attr in ['asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme']:
            fonts.attrib.pop(qn('w:'+attr), None)
        for attr in ['ascii','hAnsi','eastAsia','cs']:
            fonts.set(qn('w:'+attr), 'Times New Roman')
        st.font.color.rgb = RGBColor(0,0,0)
        st.font.size = Pt(11 if name == 'Normal' else 10 if name == 'Caption' else 14)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.05
    d.styles['Title'].font.size = Pt(19)
    for border in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'), 'nil')
    d.add_paragraph(TITLE, 'Title')
    d.add_paragraph(AUTHORS + '\nIIIT Dharwad, India\nFaculty adviser: Prof. Ramesh Athe')
    for block in blocks:
        kind = block['kind']
        if kind in ['h1','h2']:
            d.add_heading(block['text'], level=1 if kind == 'h1' else 2)
        elif kind == 'table':
            p = d.add_paragraph(block['caption'], 'Caption'); p.paragraph_format.keep_with_next = True
            t = d.add_table(rows=1, cols=len(block['headers'])); t.style = 'Table Grid'
            t.autofit = False
            widths = [Inches(6.8 * x / sum(block['widths'])) for x in block['widths']]
            for col,w in zip(t.columns,widths): col.width=w
            for cell,v in zip(t.rows[0].cells,block['headers']):cell.text=str(v)
            header = OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(header)
            for row in block['rows']:
                for cell,v in zip(t.add_row().cells,row):cell.text=str(v)
            for i,row in enumerate(t.rows):
                row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
                for cell,w in zip(row.cells,widths):
                    cell.width = w
                    for p in cell.paragraphs:
                        p.paragraph_format.space_after=Pt(3)
                        for run in p.runs:run.font.size=Pt(9);run.bold=i==0
        elif kind == 'figure':
            p = d.add_paragraph(); p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(PAPER/'figures'/block['name']),width=Inches(6.7))
            d.add_paragraph(block['caption'],'Caption')
        else:
            p = d.add_paragraph(block['text'])
            p.paragraph_format.widow_control = True
            if kind == 'ref':
                for run in p.runs:run.font.size=Pt(9)
    footer = section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    d.core_properties.title=TITLE; d.core_properties.author=AUTHORS
    d.core_properties.subject='Retrospective internal claims benchmark; verified evidence'
    d.save(OUT/'deliverables/Research_Paper.docx')


def build_verified_paper(output=None):
    blocks = content()
    styles = layout._build_styles()
    title = Paragraph(escape(TITLE), styles['title'])
    authors = Paragraph(escape(AUTHORS) + '<br/>Department of Data Science &amp; AI, IIIT Dharwad, India'
                        '<br/>Faculty adviser: Prof. Ramesh Athe', styles['author_affil'])
    header_h = title.wrap(layout.CONTENT_W, layout.PAGE_H)[1] + authors.wrap(layout.CONTENT_W,layout.PAGE_H)[1] + 26
    first_h = layout.PAGE_H-layout.MARGIN_TOP-layout.MARGIN_BOT-header_h-6
    def frame(x,y,w,h,key):
        return Frame(x,y,w,h,id=key,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    first = [frame(layout.MARGIN_X,layout.PAGE_H-layout.MARGIN_TOP-header_h,layout.CONTENT_W,header_h,'header'),
             frame(layout.MARGIN_X,layout.MARGIN_BOT,layout.COL_W,first_h,'first-left'),
             frame(layout.MARGIN_X+layout.COL_W+layout.GUTTER,layout.MARGIN_BOT,layout.COL_W,first_h,'first-right')]
    full_h=layout.PAGE_H-layout.MARGIN_TOP-layout.MARGIN_BOT
    body=[frame(layout.MARGIN_X,layout.MARGIN_BOT,layout.COL_W,full_h,'left'),
          frame(layout.MARGIN_X+layout.COL_W+layout.GUTTER,layout.MARGIN_BOT,layout.COL_W,full_h,'right')]
    out = Path(output) if output else PAPER/'IEEE_RESEARCH_PAPER.pdf'
    doc=BaseDocTemplate(str(out),pagesize=(layout.PAGE_W,layout.PAGE_H),title=TITLE,author=AUTHORS)
    doc.addPageTemplates([PageTemplate(id='FirstPage',frames=first,onPage=layout._draw_page_chrome),
                          PageTemplate(id='TwoCol',frames=body,onPage=layout._draw_page_chrome)])
    story=[title,authors,NextPageTemplate('TwoCol'),FrameBreak()]
    for b in blocks:
        kind=b['kind']
        if kind=='table':
            story.append(layout._ieee_table(b['caption'],b['headers'],b['rows'],b['widths'],styles))
        elif kind=='figure':
            path=PAPER/'figures'/b['name']
            if not path.exists():raise FileNotFoundError(path)
            story.extend(layout._ieee_figure(b['name'],b['caption'],layout.COL_W,176,styles))
        else:
            style={'h1':'h1','h2':'h2','abstract':'abstract','keywords':'keywords','ref':'ref'}.get(kind,'body')
            story.append(Paragraph(escape(b['text']),styles[style]))
    if not output:
        layout._publish_sources(story)
        # _publish_sources supplies the legacy title; replace that one title only.
        tex=PAPER/'ieee_paper.tex'
        tex.write_text(tex.read_text(encoding='utf-8').replace(
            r'\title{Healthcare Claims Fraud Detection Across Four Approaches}',r'\title{'+TITLE+'}'),encoding='utf-8')
        (PAPER/'paper_content.json').write_text(json.dumps(dict(title=TITLE,authors=AUTHORS,blocks=blocks),indent=2),encoding='utf-8')
        write_word(blocks)
    doc.build(story)
    if not output:
        shutil.copyfile(out,OUT/'deliverables/IEEE_RESEARCH_PAPER.pdf')
    print(f'Built verified research paper: {out}')
    return str(out)


if __name__ == '__main__':
    build_verified_paper()
