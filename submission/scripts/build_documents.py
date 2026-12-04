"""Build student reports and viva material from recorded model evidence.

Use the Codex bundled Python for document authoring. Numerical tables read
saved experiments. Historical milestone dates are a proposed plan, not invented
work history. The generated certificate leaves real signatures blank.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import publication_report

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'submission'
DEST=OUT/'deliverables'
TITLE='Health Insurance Fraud Intelligence: Major Project Report'
DATE='4 December 2026'
AUTHORS=[('J. Ganesh','23BDS024','Classical ML, feature engineering, XAI and manuscript'),('M. Jagadeshwar','23BDS033','Deep learning, API services and website integration'),('B. Varshith','23BDS011','Agentic workflow, tool orchestration and audit traces')]


def read(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else (default if default is not None else {})


def recorded_rows():
    rows=list(csv.DictReader((OUT/'results/metrics.csv').open(encoding='utf-8')))
    return [r for r in rows if r['split']=='test' and r['policy']=='validation_f1']


def india_chapter():
    research=read(ROOT/'Approch-1/research/india_v1/results/research.json')
    capacity=read(OUT/'results/capacity_final.json')
    public=read(ROOT/'Approch-1/research/india_v1/results/public_sensitivity.json')
    cohort=research['synthetic_cohort']['rates']['83.0']
    maximum=max(row['maximum_probability_delta'] for row in research['paired_training']['rows'])
    return ('10 India Interface, Privacy and Capacity',[
        '24 additional live Claim Intelligence cases verify the 28-feature checkpoint, calibration and raw TreeSHAP margins. 48 two-decimal counterfactual grids match independent arithmetic; all 32 displayed crossings are rechecked. Eight new uncertainty tests preserve empty sets, reject malformed calibration and prevent rounding-induced false crossings; eight operations-script tests cover stale output, late or failed requests and accurate uncertainty/cost labels. A separate retrospective diagnostic preserves 64 empty and 611 singleton sets on 675 reused holdout cases, with 611 true-label inclusions (90.52%). Empty sets require manual review. Reused validation quantiles establish no independent coverage guarantee; historical filled-set tables remain labelled separately. Scores and score-weighted amounts are unvalidated probability/cost proxies. No clinical counterfactual validity or global continuous minimality is established.',
        'The interface is English only (en-IN), with Indian digit grouping, INR inputs, IST timestamps and a self-hosted Noto Sans font. The owner removed multilingual requirements. A fixed factor of 83 INR per model unit preserves frozen model inputs. It is a demonstration mapping, not a verified exchange rate. The source workbook currency remains unknown. Valid out-of-range values produce warnings and are not clamped.',
        f'A 100-case live INR round-trip check reproduced all 1,100 frozen-model scores exactly despite mutations of excluded identifiers and India metadata. Separate paired fits of all six classical models used the same saved partitions, seed 42 and canonical hyperparameters after multiplying both money columns by 83. The maximum probability difference was {maximum:.2e}, and average precision stayed unchanged to floating-point precision.',
        'A separate authenticated AI audit exactly reconstructs 24 saved heldout vectors and checks 792 single/compare scores against independent frozen-checkpoint calculations within 1e-9, including excluded metadata mutations. Sixteen hand-calculated study-rule boundaries pass 32 HTTP checks. Eighteen AI reliability tests reject invalid probabilities, non-finite margins/logits, invalid reconstruction errors and absent or invalid fitted anomaly thresholds with HTTP 503 and no score or verdict. Guards also cover portal/batch scoring, explanations, calibration and the portable laboratory. The balanced selection tests software parity, not accuracy. The website distinguishes normalized anomaly score from raw MSE and its fitted threshold.',
        f'The synthetic metadata ablation adds claim mode, policy type, network status and six zones to produce 43 features. Generated metadata is independent of labels and augments 4,500 existing rows without adding independent observations. Results vary by model and cannot establish Indian fraud accuracy. On 50 existing synthetic India cases, eleven frozen models plus the standalone chain have mean pairwise agreement {cohort["mean_pairwise_agreement"]:.4f} and Fleiss kappa {cohort["fleiss_kappa"]:.4f} at factor 83.',
        'The owner subsequently authorized public-source retrieval. PowerShell downloaded World Bank WDI, RBI/NSO, Ministry of Health/PIB and Parliament/IRDAI publications; Node normalized 23 attributed observations. No Python program generated patient records. These national aggregates contain no complete individual claim inputs or independent fraud labels. Settlement, repudiation and outstanding status are not fraud labels. External precision, recall, F1, calibration and individual score distributions cannot be measured from them.',
        f'The World Bank 2024 GDP PPP value is {public["ppp_reference"]["value"]:.6f} INR per international dollar, API vintage {public["ppp_reference"]["source_last_updated"]}. A separate no-fit replay of the same 50 existing synthetic cases produced pairwise agreement 0.6145 and Fleiss kappa 0.1601; claim amounts were outside training range for 46/50 cases and income for 31/50. The factor-83 values were 0.8948, 0.7882 and zero out-of-range cases. This sensitivity does not validate PPP for medical claims or establish accuracy. Runtime factor remains 83. National income is not patient income, and a ratio of rounded PM-JAY totals is not an individual claim distribution.',
        f'The final capacity observation used 1,000 registered fixture accounts, {capacity["load"]["vus"]} active users, a 120-second ramp and a full 600-second hold after login completion. It issued {capacity["load"]["http_requests"]} HTTP requests with {capacity["load"]["http_errors"]} errors. Peak sampled service working set was {capacity["load"]["peak_service_working_set_bytes"]/1024**3:.3f} GiB. The test raised one-IP admission limits explicitly, preserved per-user controls, varied synthetic INR packets and used local decisions. Static latency covers SPA shells. No live LLM, batch/PDF sustained workload or 1,000-concurrent-user claim follows.',
        f'Harness v4 adds stochastic bounded evidence investigations. All {capacity["load"]["major_agent_evidence_checks"]["all_responses"].get("verified",0)} successful investigator responses pass independent content/claim-binding checks, including {capacity["load"]["major_agent_evidence_checks"]["hold_responses"].get("verified",0)} in the hold at p95 {capacity["load"]["hold_routes"]["evidence_agent"]["p95_ms"]:.2f} ms. There are no partial or invalid agent packets in this run. V4 cannot establish a speedup over earlier different mixes. This concurrent evidence check is distinct from the full 675-case model and explanation study.',
        f'Three latest simultaneous-login runs each succeeded for all 50 accounts; worst p95 was {capacity["login_burst"]["p95_ms"]/1000:.2f} seconds. The latest series met the proposed 5-second target in {capacity["target_outcomes"]["login_repetitions_meeting_target"]} of three repetitions. Earlier series each had two target misses, including p95 5.37 and 7.35 seconds in one series and 6.64 and 5.13 seconds in another; all 150 attempts in each series succeeded. No causal explanation or production readiness is established. The password work factor remains 600,000 rounds, with four portal processes and one hash slot per process. Lookup readers close before hashing and session creation atomically rechecks credentials. Initial Overview scripts measured {capacity["browser"]["initial_js_gzip_bytes"]:,} bytes gzip and fonts {capacity["browser"]["font_download_bytes"]:,} bytes. The mobile sweep passed all nine tabs and the privacy page at 360 pixels without console errors.',
        'Registration records explicit account/history consent and an adult declaration. Optional cloud consent starts off and can be withdrawn in the profile. Export, profile correction and password-confirmed active-account erasure were tested across sessions. Provider admission checks current consent before cache/network use, and raw document images are blocked. Notices remain draft pending owner grievance contact and faculty approval. These controls do not establish DPDP compliance. Eight loopback HTTPS checks passed with an existing public test certificate and client-local trust, including Secure cookies and hostname/trust rejection. No certificate was generated or installed; deployment certificates remain unverified.',
        'The original ledger already contained 155 broken claim-child references in the earliest backup. A backup-first migration preserves all 130 evaluation and 25 audit records losslessly in private quarantine on disposable test copies. Active foreign keys then pass. The real ledger remains unmigrated. Unassigned historical records and filesystem backups require operator reconciliation and are not silently represented as erased.',
        'Evidence: submission/results/capacity_final.json, submission/results/inr_equivalence.json, Approch-1/research/india_v1/results/research.json and verification.json. Protocols and limitations: docs/records/evaluations/india-v1-research.md and docs/explanation/architecture/single-host-capacity.md. These observations support an academic submission with explicit limits on external and state-of-the-art claims.'])


def major_chapter():
    study=read(OUT/'results/major_agent_evaluation.json');c=study['cohort']
    return ('11 Major-Project Evidence Investigator and XAI',[
      'The extension adds a separate authenticated Approach 3 investigator. It obtains actual intake-model evidence from Approach 1, validates it, reflects on uncertainty, model flags and study rules, and conditionally rescores displayed counterfactual candidates. Agent K and the original chain remain separate. This deterministic model-tool planner makes no LLM call and does not present hidden chain of thought as evidence.',
      'An investigation admits at most three model-tool requests within twelve elapsed seconds, with five-second socket-I/O timeouts. These are not hard real-time guarantees against hostile slow streaming. Authentication revocation or changed lineage aborts; invalid critical evidence returns HTTP 503 without a score. Failed optional rechecks remain unverified and produce partial manual review. All routes require human review.',
      'Evidence includes full-precision raw/decision scores, a validation threshold, the 28-feature intake contract, model/preprocessor/audit hashes, grouped raw-margin TreeSHAP and local study-clause references. Checks reconstruct the margin and raw-score sigmoid relationship. Attributions describe model behavior, not causation. Empty empirical sets remain empty and require review; reused validation quantiles provide no independent coverage guarantee.',
      f'All {c["cases"]} reused holdout cases passed live gateway-agent-model verification, with maximum independent checkpoint score delta {study["maximum_score_difference"]}. Reflection was selected for {c["reflection_selected"]} cases; all {c["counterfactual_rechecks_verified"]} displayed candidate rechecks reproduced. Twenty-four excluded-metadata mutations preserved model evidence. No new patient records or served weights were created. Table 4 records the substantial review workload.',
      'Counting non-routine routes as referrals yields 216 legitimate-labelled referrals and policy F1 0.27027. Broad caution creates false referrals; this does not improve classifier accuracy. The legacy combined policy uses different evidence and is not a controlled planning ablation. Previously inspected source labels cannot establish external fraud accuracy.',
      'The website exposes structured rationale references, XAI, empirical sets, actual rechecks, study clauses, executed tools and private JSON export. It checks the original canonical payload bytes and parsed content before display. An unkeyed SHA-256 digest detects corruption or mixing, not signed server identity or explanation truth. Edits clear stale output; late and tampered responses are rejected. Sixteen major-agent/load-contract units and ten browser scenarios cover these boundaries, authentication, lineage and 360px layout.',
      'The predeclared study uses the existing 675-case holdout plus 24 balanced mutation cases. Unknown label/currency provenance, a perfect post-hoc two-field shortcut and test reuse limit interpretation. Independent external data, clinician-rated explanations and subgroup fairness evidence are absent. SHAP (Lundberg and Lee, 2017), ReAct (Yao et al., 2023) and saliency sanity checks (Adebayo et al., 2018) provide context; we reproduce neither LLM ReAct nor model-randomization experiments. No state-of-the-art superiority is established.'])


def report_chapters():
    """Shared prose source used by both the Word and technical PDF builders."""
    return [
      ('1 Introduction',[
        'We built a local student platform that connects structured insurance-claim input with classical machine learning, deep learning, an inspectable agentic workflow and decision support. A reviewer can enter a claim, compare model outputs, inspect an explanation and see which local or external engine produced the final response.',
        'The supplied workbook has 4,500 rows and 270 fraud labels. A classifier that predicts every claim as legitimate reaches 94% accuracy and zero fraud recall. We therefore evaluate precision, recall, F1, average precision and ROC AUC, with the threshold and data regime stated. Software completion and classification correctness are separate results.',
        'Our objectives are to preserve a common input contract, compare saved models on shared partitions, expose mistakes and uncertainty, and make the complete local workflow reviewable during a viva. We do not claim clinical approval, legal fraud determinations, real insurer deployment or measured financial savings.']),
      ('2 Literature Review and Related Work',[
        'XGBoost uses regularized additive trees and is a strong tabular comparator (Chen and Guestrin, 2016). Broader tabular benchmarks by Grinsztajn, Oyallon and Varoquaux (2022) motivate evaluating trees alongside neural models. Our small workbook experiment does not reproduce their full benchmark or establish universal model superiority.',
        'TabTransformer uses attention over contextual categorical representations (Huang et al., 2020). The project uses a compact attention-based comparator on a frozen numerical feature contract, so an architecture label should not imply exact reproduction of the paper. The same caution applies to the CNN, because adjacency of encoded columns has no established clinical spatial meaning.',
        'SHAP provides a formal additive attribution framework (Lundberg and Lee, 2017). A directional feature bar chart is not automatically SHAP. ReAct (Yao et al., 2023) motivates combining tools and generated responses, but a bounded deterministic workflow remains distinct from an autonomous fraud investigator.']),
      ('3 Dataset Analysis and Preprocessing',[
        'The dataset audit records 19 columns, 4,230 Legitimate rows and 270 Fraud rows, no missing cells and no complete duplicate rows. Dates span 9 July 2022 to 8 July 2024. Origin, currency, label adjudication protocol and institutional permissions are undocumented. A matching SHA-256 hash checks file identity and cannot authenticate clinical truth.',
        'ClaimStatus is excluded because a post-adjudication field can leak the outcome. High-cardinality identifiers and near-unique diagnosis and procedure codes are also excluded. Cluster remains unexplained: 267 of 270 fraud labels occur in Cluster 1. We preserve the baseline for reproducibility and evaluate an intake contract without Cluster.',
        'A post-hoc depth-two tree fitted on all 4,500 rows reproduces every label using PatientIncome <= 52,776.375 and ClaimAmount > 7,462.89990234375. This independently verified in-sample shortcut is not a held-out result or proof of the label-generation process. High internal model scores can reflect recovery of this simple separation rather than general clinical fraud detection.',
        'The frozen baseline expands a raw date into year, month and weekday. Seven numeric features and 22 one-hot columns produce 29 encoded features. It has 11 raw fields, including one date field, rather than the assumed 13 in earlier instructions. Training-only preprocessing fits scaling, imputation and categories before transforming validation or test rows.',
        'The shared random partitions contain 3,150 training, 675 validation and 675 test rows, with 189, 41 and 40 fraud labels. Intake removes Cluster for 28 features. The no-amount regime removes both Cluster and ClaimAmount for 27. Chronological intake evaluates later dates using 28 features.']),
      ('4 Classical Machine Learning and Dense Reference',[
        'Logistic Regression gives a regularized linear baseline. Random Forest averages bootstrap trees. XGBoost fits regularized gradient-boosted trees, histogram gradient boosting bins values for split search, and the RBF SVM learns a nonlinear margin. A separate scikit-learn DenseMLP provides a dense reference in the first workspace.',
        'For the stratified training split, the negative-to-positive count is 2,961/189 = 15.6667. Positive weighting increases the loss contribution from missed fraud. It does not guarantee equal gradients or calibrated probabilities. The training labels determine this ratio, and chronological splits can have different counts.',
        'The stored multi-regime experiment selects thresholds using validation F1 and reports test metrics afterward. A sigmoid transformation of an SVM margin is bounded but is not fitted Platt calibration. Calibration requires a separate fitting procedure and reliability analysis. The website names score types and retains model disagreement rather than inventing a consensus certainty.']),
      ('5 Deep Neural Architectures',[
        'Approach 2 includes MLP, ResidualMLP, CNN1D, TabTransformer and Autoencoder. Supervised networks optimize weighted binary classification loss, use validation-based checkpoint selection and run in inference mode for predictions. Residual shortcuts assist optimization, while attention mixes feature representations.',
        'The saved Autoencoder is trained to reconstruct normal inputs. Its validation-derived threshold is approximately 0.1286. The stored natural-prevalence test result has F1 0.0299 and average precision 0.0523, detecting one of forty fraud labels at its operating point. We retain this failure because reconstruction anomaly and fraud classification are different tasks.',
        'An anomaly score is not a calibrated fraud probability. Model names, architecture variants, thresholds and checkpoint provenance must accompany comparisons. Table values from the Approach 2 files can differ from the shared three-network experiment because their operating policies and implementations differ.',
        'The modern supplement uses the official TabM 0.0.3 implementation with train-only piecewise-linear numerical embeddings, native categorical indices and seeds 42, 43 and 44 on intake and chronological partitions. A fixed CPU configuration uses two width-128 blocks, 16 members, dropout 0.1, AdamW at 0.002 and validation AP checkpoint selection. Each seed and the predeclared probability mean receive validation-F1 thresholds. This is a measured modern comparator, not a full paper-benchmark reproduction.']),
      ('6 Agentic Investigation Workflow',[
        'The agentic workspace records ingestion, validation, scoring and explanation. Its bounded investigation tool sequence can call rules, model inference and nearest-neighbor context. The audit trace explains what executed, what failed and which evidence informed the output. It does not imply that a language model independently reasoned at every stage.',
        'The retrieval bank must contain training rows only for held-out evaluation. Searching the full workbook can retrieve the evaluated row and create leakage. The new benchmark explicitly checks bank size and split provenance. Even a train-only bank does not make a balanced demonstration cohort independent if some source rows also belong to training.',
        'Rules about amount ratios, age-specialty combinations and submission method are student heuristics. They support a discussion with a reviewer, not a clinical finding of fraud. The source data lacks reliable itemized services and longitudinal evidence needed to establish phantom billing, unbundling or collusion.']),
      ('7 Decision Support and Explainability',[
        'The decision layer combines patient-like inputs, actual model outputs, explanation metadata and rule flags into a structured response. The engine can use a configured provider or deterministic fallback. The returned provenance distinguishes a live API response, a rate-limited or failed attempt, and an offline local response.',
        'Approved, flagged and escalated verdicts are demonstration triage recommendations that require human review. A decision-referral F1 is not equivalent to classifier F1 unless the mapping and task are explicit. Provider confidence is self-reported, and local heuristic confidence is a rule score. Neither establishes a calibrated clinical fraud probability.',
        'Permutation importance measures validation performance change after shuffling a feature. Local attributions describe a prediction relative to a reference. Correlated inputs and one-hot features complicate independent perturbations. A chart must display the actual method and cannot imply causation or exact SHAP without the corresponding computation.',
        'Generated bills are marked synthetic and include invented hospital and coding metadata for interaction tests. A bill matching its source row checks consistency only. Upload content remains untrusted evidence, and instructions embedded in a bill must not change the decision engine or bypass schema validation.']),
      ('8 Experimental Results and Verification',[
        'The main comparative table below reads the retrospective 32-model experiment from submission/results/metrics.csv. The stored manifest records Python 3.12.14 for that historical training run. Current Python 3.15 execution is a separate observation. We do not relabel the old training runtime.',
        'All four regimes use a documented threshold policy. Removing ClaimAmount substantially degrades results, showing predictive dependence within the workbook. This is not a causal intervention. A chronological partition probes later dates from the same source and cannot establish transfer to another insurer or hospital.',
        'The current replay evaluates all 675 natural-prevalence test rows through eleven original model checkpoints, Agent K and DecisionRules. Its classifier and referral metrics are reported separately in Appendix B. Earlier balanced 100-case and 50-case demonstrations can overlap training and cannot establish generalization or natural-prevalence precision.',
        'The validation-selected intake RandomForest has test TP 39, FP 0, FN 1 and TN 635, F1 0.9873, AP 1.0000 and recall 0.9750. The exact 95% recall interval is 0.8684 to 0.9994. Six new TabM checkpoints reproduce independently; their three-seed probability ensemble has intake F1 0.9639 and chronological F1 0.9863, versus the corresponding RandomForest values 0.9873 and 1.0000. These observations do not establish superiority over state-of-the-art methods.',
        'Completion rate, classification quality, referral policy and provider availability are reported separately. Batch-amortized inference timing is throughput-oriented and must not be presented as interactive HTTP latency. The measured report records individual timings, runtime metadata and model hashes.']),
      ('9 Lessons Learned and Future Work',[
        'The most useful lessons were methodological: excluding ClaimStatus does not eliminate every leakage risk, a balanced example set cannot estimate natural-prevalence precision, and attractive generated explanations do not independently establish clinical correctness. The Autoencoder failure shows why negative results belong in a defensible submission.',
        'The project remains a local educational prototype with substantial internal benchmark evidence. Unknown data origin, repeated retrospective test use, sensitive demographic variables and absent clinical review limit external conclusions. No subgroup fairness, privacy certification, prospective savings or real-world safety claim is made.',
        'The next research stage should document source permissions and label construction, isolate an external test cohort, measure subgroup errors with uncertainty and evaluate explanation quality with blinded human reviewers. Operational work would additionally require access control review, reviewed privacy policy, representative hardware capacity validation and independent security assessment.']),india_chapter(),major_chapter(),publication_report.chapter(ROOT)]


def base():
    d=Document();s=d.sections[0]
    s.page_width=Inches(8.27);s.page_height=Inches(11.69)
    s.top_margin=s.bottom_margin=Inches(.72);s.left_margin=s.right_margin=Inches(.8)
    for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3']:
        st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
        st.font.size=Pt(11);st.paragraph_format.space_after=Pt(7);st.paragraph_format.line_spacing=1.12
        for border in list(st.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    d.styles['Title'].font.size=Pt(24);d.styles['Title'].font.bold=True
    d.styles['Heading 1'].font.size=Pt(16);d.styles['Heading 1'].font.bold=True
    d.styles['Heading 2'].font.size=Pt(12);d.styles['Heading 2'].font.bold=True
    d.styles['Normal'].paragraph_format.widow_control=True
    footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    d.core_properties.title=TITLE;d.core_properties.author='J. Ganesh; B. Varshith; M. Jagadeshwar'
    d.core_properties.subject='BTech student project with internal model evaluation'
    return d


def paragraph(d,text,style=None):
    q=d.add_paragraph(text,style);q.paragraph_format.widow_control=True;return q


def heading(d,text,new_page=False):
    q=d.add_heading(text,1);q.paragraph_format.page_break_before=new_page
    return q


def table(d,headers,rows):
    t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid'
    for c,v in zip(t.rows[0].cells,headers):c.text=str(v)
    pr=t.rows[0]._tr.get_or_add_trPr();pr.append(OxmlElement('w:tblHeader'))
    for row in rows:
        for c,v in zip(t.add_row().cells,row):c.text=str(v)
    for ri,row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for cell in row.cells:
            for q in cell.paragraphs:
                q.paragraph_format.space_after=Pt(3);q.paragraph_format.space_before=Pt(3)
                for r in q.runs:r.font.size=Pt(9);r.bold=ri==0
    paragraph(d,'')
    return t


def figure(d,name,caption):
    p=OUT/'figures'/name
    if not p.exists():p=ROOT/'Approch-1/paper/figures'/name
    if not p.exists():raise FileNotFoundError('Required report figure: '+name)
    if p.exists():
        d.add_picture(str(p),width=Inches(6.35))
        q=paragraph(d,caption);q.paragraph_format.space_after=Pt(9)
        for r in q.runs:r.italic=True;r.font.size=Pt(9)


def project_report():
    DEST.mkdir(parents=True,exist_ok=True)
    d=base()
    paragraph(d,'INDIAN INSTITUTE OF INFORMATION TECHNOLOGY DHARWAD')
    paragraph(d,TITLE,'Title')
    paragraph(d,'BTech in Data Science and Artificial Intelligence')
    paragraph(d,'Major Project student submission')
    paragraph(d,DATE)
    table(d,['Student','Roll number'],[[a,b] for a,b,_ in AUTHORS])
    paragraph(d,'Faculty adviser: Prof. Ramesh Athe')
    paragraph(d,'Department of Data Science and Artificial Intelligence')
    paragraph(d,'IIIT Dharwad, Karnataka, India')
    paragraph(d,'This report documents an internal benchmark and local demonstration. Independent clinical validation and genuine institutional sign-off are outside the measured evidence.')
    heading(d,'Certificate for Institutional Review',True)
    paragraph(d,'This certificate page is prepared for review by the named students and faculty adviser. It does not assert that signatures, examination approval or certification have already been obtained. The final wording and dates should be confirmed through the institution before submission.')
    paragraph(d,'Project title: Health Insurance Fraud Detection Across Four Approaches')
    for name,roll,_ in AUTHORS:
        q=paragraph(d,'Signature: ____________________    Date: ____________________')
        q.paragraph_format.space_before=Pt(45);q.paragraph_format.keep_with_next=True
        paragraph(d,f'{name} ({roll})')
    q=paragraph(d,'Faculty adviser signature: ____________________    Date: ____________________')
    q.paragraph_format.space_before=Pt(45);q.paragraph_format.keep_with_next=True
    paragraph(d,'Prof. Ramesh Athe, faculty adviser')
    heading(d,'Declaration and Acknowledgements',True)
    paragraph(d,'We submit this report for academic review. The implementation combines established open-source algorithms with project-specific preprocessing, APIs, web interfaces and audit tooling. The citations and artifact paths identify the underlying methods and evidence. The students must confirm this declaration and any institutional requirements before signing.')
    paragraph(d,'The author names, roll numbers and faculty adviser are supplied in the project brief. Individual ownership below is a proposed responsibility matrix to confirm with the team. This report does not invent attendance, hours worked, historical approvals or clinical endorsements.')
    paragraph(d,'We acknowledge the open-source libraries used for model training, inference, visualization and document generation. References identify the primary algorithm papers and official API documentation. The adviser and students should review the conclusions and authorship before formal publication.')
    heading(d,'Executive Abstract',True)
    paragraph(d,'The project connects classical ML, five deep-learning architectures, a bounded agentic investigation workflow and decision support in one local website. The workbook contains 4,500 claims with 6% fraud labels. Shared retrospective model experiments evaluate baseline, intake, no-amount and chronological regimes. Tree ensembles perform strongly internally while an Autoencoder provides a retained negative result. The current 675-case original-checkpoint replay separates classifier scores from referral workloads. Six official TabM checkpoints add a three-seed modern comparison on intake and chronological regimes, without improving the observed RandomForest F1. The system records engine provenance and supports offline fallback. Dataset provenance, retrospective test reuse and lack of clinical validation limit external conclusions.')
    heading(d,'Contents')
    def contents_entry(value):
        q=paragraph(d,value);q.paragraph_format.space_after=Pt(0)
        for run in q.runs:run.font.size=Pt(10.5)
    for title,_ in report_chapters():contents_entry(title)
    contents_entry('Appendix A  Reproducibility commands and evidence paths')
    contents_entry('Appendix B  Current measured execution results')
    contents_entry('Appendix C  Team ownership and viva material')
    contents_entry('Appendix D  Modern TabM experiment and paired uncertainty')
    contents_entry('Appendix E  Matched policy and evidence-fault study')
    heading(d,'List of Figures and Tables')
    paragraph(d,'Figure 1  Verified intake precision-recall curves\nFigure 2  Current service boundaries\nFigure 3  Verified four-regime performance\nTable 1  Shared baseline test metrics\nTable 2  Four-regime F1 comparison\nTable 3  Synthetic India metadata ablation\nTable 4  Major-agent evidence and review workload\nTable 5  Final hold-window HTTP latency\nTable 6  Current workbook replay\nTable 7  Proposed student ownership\nTable 8  Modern TabM seed and ensemble results\nTable 9  Same-model matched routing policies\nTable 10  Controlled evidence-fault outcomes')
    rows=recorded_rows()
    for title,paras in report_chapters():
        heading(d,title,True)
        for text in paras:paragraph(d,text)
        if title.startswith('10 '):
            india=read(ROOT/'Approch-1/research/india_v1/results/research.json')
            caption=paragraph(d,'Table 3. Synthetic metadata ablation at one seed. Historical test reused; no external accuracy inference.')
            caption.paragraph_format.keep_with_next=True
            paired_table=table(d,['Model','Base F1','India F1','AP delta'],[[r['model'],f"{r['baseline_f1']:.4f}",f"{r['india_v1_f1']:.4f}",f"{r['india_v1_ap_delta']:+.4f}"] for r in india['paired_training']['rows']])
            for row in paired_table.rows[:-1]:
                for cell in row.cells:
                    for paragraph_in_cell in cell.paragraphs:paragraph_in_cell.paragraph_format.keep_with_next=True
        if title.startswith('3 '):figure(d,'verified_intake_pr.png','Figure 1. Intake precision-recall curves from frozen checkpoint predictions. Prevalence and threshold policy are stated in the accompanying manuscript.')
        if title.startswith('6 '):figure(d,'system_architecture_current.png','Figure 2. Current independent service boundaries and default localhost ports. The portable lab is a separate entry point.')
        if title.startswith('8 '):
            paragraph(d,'Table 1. Shared historical baseline test metrics at validation-selected F1 thresholds.')
            vals=[r for r in rows if r['scenario']=='baseline']
            table(d,['Model','Precision','Recall','F1','AP'],[[r['model'],*[f'{float(r[k]):.4f}' for k in ['precision','recall','f1','ap']]] for r in vals])
            paragraph(d,'Table 2. Test F1 across the stored four regimes. These are retrospective internal results.')
            table(d,['Model','Baseline','Intake','No amount','Temporal'],[[n,*[f"{float(next(r for r in rows if r['scenario']==s and r['model']==n)['f1']):.4f}" for s in ['baseline','intake','no_amount','temporal']]] for n in [r['model'] for r in vals]])
            figure(d,'verified_regime_f1.png','Figure 3. Reproduced four-regime test F1 at validation-selected thresholds. Sensitivity is not causality.')
        if title.startswith('11 '):
            major=read(OUT/'results/major_agent_evaluation.json');mc=major['cohort']
            caption=paragraph(d,'Table 4. Verified major-agent evidence and review workload. Reused internal labels; policy metrics are separate from model accuracy.')
            caption.paragraph_format.keep_with_next=True
            table(d,['Quantity','Observed'],[['Cases / source positives',f"{mc['cases']} / {mc['source_positive_labels']}"],['Routine / manual / SIU',f"{mc['routes']['ROUTINE_REVIEW']} / {mc['routes']['MANUAL_REVIEW']} / {mc['routes']['ESCALATE_TO_SIU']}"],['Verified candidate rechecks',str(mc['counterfactual_rechecks_verified'])],['Referral TP / FP / FN / TN','40 / 216 / 0 / 419'],['Referral precision / recall / F1',f"{mc['referral_precision']:.5f} / {mc['referral_recall']:.4f} / {mc['referral_f1']:.5f}"]])
    heading(d,'Appendix A Reproducibility and Evidence',True)
    manifest=read(OUT/'results/run_manifest.json')
    paragraph(d,'Historical training run: '+manifest.get('generated_utc','not recorded')+'; Python '+manifest.get('python','not recorded')+'. Current inference runtime is recorded separately by the new verification report.')
    for command in ['python submission/scripts/restore_private_inputs.py --legacy','python submission/scripts/audit_research_results.py','python scripts/verify/verify_major_agent.py --offline','python Approch-2-DL/scripts/train_modern_baseline.py --verify-only','python submission/scripts/verify.py','python tests/e2e/run_all_e2e.py','python submission/scripts/audit_release_security.py','python Approch-1/scripts/generate_verified_paper.py','npm --prefix frontend run build','npm --prefix backend/node-api run build']:
        paragraph(d,command)
    paragraph(d,'See the repository runbook for the exact interpreter, launch commands and latest browser report. A command listed here is a reproduction instruction, not evidence that it passed in this document build.')
    capacity=read(OUT/'results/capacity_final.json')
    capacity_caption=paragraph(d,'Table 5. Final 100-user hold-window HTTP latency. Targets are proposed.')
    capacity_caption.paragraph_format.keep_with_next=True
    capacity_table=table(d,['Route','Requests','p95 ms','Target ms'],[[name,str(row['requests']),str(row['p95_ms']),str(capacity['load']['proposed_hold_checks'].get(name,{}).get('target_p95_ms_below','—'))] for name,row in capacity['load']['hold_routes'].items()])
    for row in capacity_table.rows[:-1]:
        for cell in row.cells:
            for paragraph_in_cell in cell.paragraphs:paragraph_in_cell.paragraph_format.keep_with_next=True
    heading(d,'Appendix B Current Execution Results',True)
    current=read(OUT/'results/workbook_replay_current.json')
    if current:
        paragraph(d,'Source: submission/results/workbook_replay_current.json. All 675 test claims preserve natural source prevalence (40 fraud labels). These original checkpoint operating points differ from validation-selected shared models. DecisionRules measures a referral policy, not a calibrated fraud classifier.')
        paragraph(d,'Table 6. Original checkpoint and policy replay at historical operating points.')
        table(d,['Model','Precision','Recall','F1','TP / FP / FN'],[[r['model'],*[f'{r[k]:.4f}' for k in ['precision','recall','f1']],f"{r['confusion_matrix'][1][1]} / {r['confusion_matrix'][0][1]} / {r['confusion_matrix'][1][0]}"] for r in current['metrics']])
        paragraph(d,'The combined review handoff refers 219 of 675 cases: 40 fraud labels and 179 legitimate rows. It has recall 1.0000 but referral F1 0.3089. The classifier, rules and combined handoff are distinct tasks. No measured monetary savings or clinical finding follows from these referrals.')
        paragraph(d,'The local full replay median is 191.626 ms and p95 332.628 ms while other jobs shared the workstation. This observation is not isolated HTTP latency, a load-test guarantee or a batch-amortized model benchmark. Cloud outcomes in earlier telemetry are dated records, not evidence of current provider availability.')
    else:paragraph(d,'The current measured execution report was not available at build time. No completion rate or new model metrics are invented. Rebuild this report after the verification script completes.')
    heading(d,'Appendix C Student Ownership and Viva Preparation',True)
    paragraph(d,'Table 7. Proposed responsibility matrix from the project brief. Confirm actual contributions with each student.')
    table(d,['Student','Roll','Proposed responsibility'],AUTHORS)
    paragraph(d,'The accompanying VIVA_VOCE_PREPARATION_GUIDE.md contains more than fifty technical questions and concise answers. PROJECT_LOGBOOK.md distinguishes the proposed September-November schedule from observed verification work. Genuine historical entries must be supplied by the team.')
    heading(d,'Appendix D Modern TabM Results',True)
    modern=read(OUT/'results/modern_baseline.json')
    if modern.get('status')!='completed':raise ValueError('A completed modern experiment is required for the current project report')
    paragraph(d,'Table 8. Independent seeds and the predeclared three-seed probability mean. Every threshold uses validation labels only. Intake test N=675 (40 fraud labels); chronological test N=671 (37). Whole-day chronological boundaries produce unequal partition sizes.')
    vals=[]
    for regime in modern['results']:
        for run in regime['seed_results']:
            m=run['test']; vals.append([regime['scenario'],str(run['seed']),f"{m['f1']:.4f}",f"{m['ap']:.4f}",f"{m['tp']} / {m['fp']} / {m['fn']}"])
        m=regime['seed_ensemble']['test']; vals.append([regime['scenario'],'Mean ensemble',f"{m['f1']:.4f}",f"{m['ap']:.4f}",f"{m['tp']} / {m['fp']} / {m['fn']}"])
    table(d,['Regime','Seed / aggregate','F1','AP','TP / FP / FN'],vals)
    for regime in modern['results']:
        ci=regime['paired_ensemble_minus_reference']['intervals']['delta_f1']
        delta=regime['seed_ensemble']['test']['f1']-regime['reference_random_forest']['f1']
        paragraph(d,f"{regime['scenario'].capitalize()}: ensemble minus RandomForest F1 = {delta:.4f}; paired stratified 95% bootstrap interval [{ci[0]:.4f}, {ci[1]:.4f}] from 1,000 replicates (seed 20261201).")
    paragraph(d,'Intervals condition on observed class counts, fixed trained models and validation-selected thresholds. They omit retraining and external-domain uncertainty. Intake ensemble Brier/ECE are 0.00790/0.01213 and chronological values 0.00348/0.00587; these are descriptive diagnostics, not calibration certification. TabPFN, external insurer data and a full state-of-the-art benchmark remain unmeasured. The deployed RandomForest is unchanged.')
    d.add_heading('Supplementary repeated cross-validation',2)
    supplement=read(OUT/'results/research_audit.json')
    paragraph(d,'The separate five-times-five stratified cross-validation supplement performs 425 in-memory fits across seventeen configurations. Each outer training partition uses an 80/20 fitting/calibration split; outer test labels never select a threshold or isotonic mapping. These new classical configurations differ from the frozen shared checkpoints and the modern neural protocol, so their scores are reported separately.')
    cv=supplement['cross_validation']['summary']
    for name in ['intake','no_amount','no_income','no_amount_no_income']:
        row=next(r for r in cv if r['feature_set']==name and r['model']=='RandomForest')
        paragraph(d,f"RandomForest {name}: mean AP {row['ap']['mean']:.4f}, corrected 95% interval [{row['ap']['ci95'][0]:.4f}, {row['ap']['ci95'][1]:.4f}].")
    paragraph(d,'RESEARCH_AUDIT.md contains all fold-level summaries, calibration and subgroup diagnostics. Its cost reductions assume a review cost and prevention of fraudulent payment; they are not measured savings. Conformal-style coverage is empirical after validation reuse. The Claim Intelligence/operations extension is mounted by the current webapp; it remains distinct from deployed model selection and the new bounded Approach 3 investigator.')
    publication_report.appendix(ROOT,d,heading,paragraph,table)
    heading(d,'References',True)
    refs=[('XGBoost','https://arxiv.org/abs/1603.02754'),('Tree and neural tabular benchmarks','https://arxiv.org/abs/2207.08815'),('TabTransformer','https://arxiv.org/abs/2012.06678'),('SHAP','https://arxiv.org/abs/1705.07874'),('ReAct','https://arxiv.org/abs/2210.03629'),('Average precision API','https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html'),('Leakage prevention','https://scikit-learn.org/stable/common_pitfalls.html'),('Weighted neural loss','https://docs.pytorch.org/docs/stable/generated/torch.nn.BCEWithLogitsLoss.html')]
    for i,(label,url) in enumerate(refs,1):paragraph(d,f'[{i}] {label}. {url}')
    paragraph(d,'[9] TabM: Advancing Tabular Deep Learning with Parameter-Efficient Ensembling (ICLR 2025). https://arxiv.org/abs/2410.24210. Official implementation: https://github.com/yandex-research/tabm')
    paragraph(d,'[10] Accurate predictions on small data with a tabular foundation model (Nature, 2025). https://doi.org/10.1038/s41586-024-08328-6. Related work only; TabPFN was not measured here.')
    paragraph(d,'[11] World Bank WDI, India GDP PPP, PA.NUS.PPP, vintage 11 November 2026. https://api.worldbank.org/v2/country/IND/indicator/PA.NUS.PPP?format=json&date=2024. Retrieved 2 December 2026; CC BY 4.0 and additional terms.')
    paragraph(d,'[12] RBI / NSO, Current-price macroeconomic aggregates, table 1, 31 July 2026. https://www.rbi.org.in/scripts/PublicationsView.aspx?Id=23826. Base-year and estimate distinctions retained.')
    paragraph(d,'[13] Ministry of Health and Family Welfare, Update on AB PM-JAY, PIB, 4 August 2026, release 2294278. https://www.pib.gov.in/PressReleasePage.aspx?PRID=2294278. Rounded cumulative national totals.')
    paragraph(d,'[14] Ministry of Finance / IRDAI, Rajya Sabha question 2473, annex I, page 2, 17 December 2024. https://sansad.in/getFile/annex/266/AU2473_BlHU8I.pdf?source=pqars. Settlement outcomes are not fraud labels.')
    paragraph(d,'[15] Adebayo et al., Sanity Checks for Saliency Maps, NeurIPS 2018. https://arxiv.org/abs/1810.03292. Related explanation-validation context; no model-randomization replication is claimed.')
    paragraph(d,'[16] Yao et al., tau-bench: A benchmark for tool-agent-user interaction in real-world domains, 2024. https://arxiv.org/abs/2406.12045. Related work; no matched comparison is claimed.')
    paragraph(d,'[17] Zhu et al., Establishing best practices for building rigorous agentic benchmarks, arXiv:2507.02825v5, 2025. https://arxiv.org/abs/2507.02825.')
    paragraph(d,'[18] Collins et al., TRIPOD+AI statement, BMJ 385:e078378, 2024. https://doi.org/10.1136/bmj-2023-078378. Transparency guidance; no complete clinical reporting assessment is asserted.')
    paragraph(d,'Project evidence: submission/results/research_verification.json, workbook_replay_current.json, modern_protocol.json, modern_baseline.json, modern_verification.json and security_audit.json. The source workbook and per-row arrays are private, ignored and excluded from the shareable archive.')
    d.save(DEST/'Project_Report.docx')
    return DEST/'Project_Report.docx'


def research_word():
    """Use the same verified content, tables and figures as the PDF manuscript."""
    import sys
    sys.path.insert(0, str(ROOT/'Approch-1/scripts'))
    from generate_verified_paper import write_word
    source = ROOT/'Approch-1/paper/paper_content.json'
    if not source.exists():
        raise FileNotFoundError('Build the verified PDF paper before its Word companion')
    write_word(json.loads(source.read_text(encoding='utf-8'))['blocks'])


def viva_material():
    qa=[
    ('What problem does this project solve','It connects claim input, saved model inference, explanations and an auditable triage demonstration in one local interface. It does not establish real insurer deployment.'),
    ('Why is accuracy misleading here','Only 6% of rows are fraud-labeled. Predicting all legitimate gives 94% accuracy and zero fraud recall.'),
    ('Why report average precision','AP summarizes precision as recall grows and is informative for rare positives. It depends on prevalence and is not the same as trapezoidal PR area.'),
    ('How is F1 calculated','F1 = 2TP/(2TP+FP+FN). It depends on the operating threshold and ignores true negatives.'),
    ('What does ROC AUC measure','It measures positive-negative score ranking, with tie handling. It is threshold independent but does not directly specify review workload.'),
    ('What is the positive loss weight','For the random training split it is 2961/189 = 15.6667. It upweights positive errors and is derived from training labels only.'),
    ('Does class weighting calibrate probabilities','No. Better class sensitivity and probability calibration are different properties.'),
    ('Why exclude ClaimStatus','A post-adjudication status can expose outcome information unavailable at intake. Excluding it reduces a known leakage risk.'),
    ('Does removing status guarantee no leakage','No. Cluster construction, duplicate identities, retrieval-bank overlap and test reuse also require scrutiny.'),
    ('What is the actual feature contract','The historical baseline has seven numeric columns and twenty-two one-hot columns, totaling 29. It uses year, month and weekday, without adding a new day feature.'),
    ('How many raw fields are used','The implemented contract has 11 raw fields including one date field. The serialized preprocessor, rather than an assumed prompt count, is authoritative.'),
    ('Why fit preprocessing on training rows only','Using test statistics leaks information about the evaluation distribution. Validation and test rows must use transform, not fit.'),
    ('How are dates handled','Deterministic calendar expansion precedes training-only scaling. Chronological evaluation keeps whole dates together at split boundaries.'),
    ('Why question Cluster','Its provenance and availability are undocumented, and 267 of 270 fraud labels occur in Cluster 1.'),
    ('What does the intake ablation remove','Cluster is removed, leaving 28 encoded features on shared random row partitions.'),
    ('What does the no-amount ablation test','It removes Cluster and ClaimAmount, leaving 27 features. The performance drop indicates predictive dependence, not causality.'),
    ('What does chronological testing establish','It tests later dates within the same workbook. It does not establish transfer to new insurers or hospitals.'),
    ('Why keep validation and test separate','Validation selects thresholds and neural checkpoints. Test data should only describe final performance.'),
    ('Has the historical test remained untouched','No. Earlier project analyses inspected it, so results are retrospective internal comparisons.'),
    ('How is a threshold selected','The shared historical experiment maximizes validation F1 over candidate thresholds, with documented tie resolution. It does not optimize on test F1.'),
    ('Why do model tables have different F1 values','Checkpoint implementations, splits and default versus validation-selected thresholds can differ. Every table must label its operating policy.'),
    ('What does Random Forest average','It averages predictions from bootstrap-trained decision trees using feature randomness to reduce correlation.'),
    ('What makes XGBoost different','It adds regularized trees using gradient and Hessian information. Its result still depends on data and parameter choices.'),
    ('What is the RBF kernel','K(x,x prime) = exp(-gamma times squared Euclidean distance). Scaling affects distances and therefore the decision boundary.'),
    ('Is a sigmoid of an SVM margin Platt calibration','No. Platt calibration requires fitting sigmoid parameters using an appropriate calibration procedure.'),
    ('Why include Logistic Regression','It supplies an interpretable linear baseline and helps assess whether nonlinear model complexity adds useful discrimination.'),
    ('What does histogram boosting do','It bins continuous features to evaluate split candidates efficiently and builds additive trees.'),
    ('Why include DenseMLP separately','The first workspace uses a scikit-learn dense reference. It must not be silently substituted for the PyTorch MLP checkpoint.'),
    ('What is weighted binary cross entropy','It penalizes y log p and (1-y) log(1-p), multiplying positive contributions by a training-derived weight.'),
    ('How do residual connections help','They add a shortcut to a learned transformation and can ease optimization, without guaranteeing better generalization.'),
    ('What is questionable about CNN1D on encoded columns','Adjacent one-hot and numeric features have no established spatial neighborhood. Convolutional locality is an experimental assumption.'),
    ('How does attention differ from convolution','Attention learns interactions across representations; convolution shares local filters over positions. Neither guarantees superior performance here.'),
    ('Is this the exact published TabTransformer','It is a compact attention-based project comparator on the frozen numeric contract, not a full reproduction of the paper.'),
    ('Why did the Autoencoder fail','Reconstruction error is weakly aligned with this fraud label. Normal-looking fraud can reconstruct well and unusual legitimate rows can reconstruct poorly.'),
    ('What is its stored test result','Approximately F1 0.0299 and AP 0.0523 at its saved threshold, detecting one of forty fraud labels.'),
    ('Can anomaly score be called fraud probability','No. Reconstruction error and a rescaled anomaly score are not calibrated supervised probabilities.'),
    ('Why preserve a failed model','It provides honest negative evidence, exposes task mismatch and supports student reflection.'),
    ('What is the agentic pipeline','A bounded sequence of ingestion, validation, scoring and explanation, with actual tool outputs recorded.'),
    ('Does an audit trace prove independent AI reasoning','No. A deterministic pipeline can produce an audit trail. Each engine and tool must be named accurately.'),
    ('Why restrict nearest-neighbor retrieval','A full-workbook bank can retrieve the evaluated row. Train-only retrieval prevents this direct held-out leakage route.'),
    ('Does train-only retrieval make the core100 independent','No. Some balanced demonstration rows may themselves be training rows. The cohort is an execution sample.'),
    ('What do the 100 cases establish','They exercise model paths, document generation, response schemas and persistence. They do not estimate natural-prevalence generalization.'),
    ('Why balance the demonstration cohort','It gives enough positive and negative examples to exercise both paths. Its 50% prevalence differs from actual source prevalence.'),
    ('Are the bills real hospital invoices','No. They are generated demonstration documents with synthetic clinical metadata and explicit markings.'),
    ('Can this dataset prove phantom billing','No. Itemized services, longitudinal records and independently investigated outcomes are missing.'),
    ('What does a bill consistency check prove','It checks agreement with supplied claim values, not clinical truth or real invoice authenticity.'),
    ('How does provider fallback work','Network failure, rate limits or invalid responses trigger local deterministic support. The returned provenance identifies the engine used.'),
    ('Does a configured API key prove a live call','No. Only actual successful request telemetry proves completion, and it still does not establish explanation quality.'),
    ('How should decision confidence be interpreted','As provider self-report or heuristic score, not a calibrated clinical probability.'),
    ('What prevents hallucination','Structured prompts, schema validation and evidence separation limit errors, but cannot guarantee factual correctness. Human review remains required.'),
    ('What does an approval verdict mean','A demonstration triage suggestion. It is not insurer payment authorization or a legal finding.'),
    ('How is decision performance compared','With an explicit referral mapping and retained verdict distribution. Policy triage is not silently equated to classifier probability quality.'),
    ('What is permutation importance','The change in validation performance after shuffling a feature, which measures model reliance under that perturbation.'),
    ('Are local bars always SHAP','No. The application must name whether it computed SHAP, perturbation effects or a directional approximation.'),
    ('Do feature contributions establish causation','No. They describe a model and a reference, and correlated features complicate interpretation.'),
    ('Why separate inference and HTTP latency','HTTP work includes preprocessing, explanation, persistence and possibly network calls. Batch time divided by rows measures amortized throughput.'),
    ('Why store hashes and runtime versions','They improve traceability to the actual source and model artifacts. They do not authenticate clinical correctness.'),
    ('Why distinguish Python 3.12 and 3.15','The archived training manifest records 3.12.14. Current inference can be tested under 3.15 without rewriting historical provenance.'),
    ('What remains before real-world deployment','Independent data, clinical review, fairness assessment, privacy and security evaluation, representative load tests and institutional oversight.'),
    ('Are project history and signatures verified','No historical hours or signatures are invented. The logbook labels the proposed schedule and leaves actual confirmation to the students and adviser.'),
    ('What is the strongest defensible conclusion','The project provides a reproducible local comparison and audit workflow on an internal workbook, with clear model failures and limits.'),
    ('What makes the major-project investigator agentic','It obtains real model evidence, checks it, conditionally plans candidate rechecks from uncertainty and rule signals, and verifies evidence references before human handoff. Its deterministic bounded planner is separate from the legacy chain and Agent K.'),
    ('Does the new investigator use an LLM or reproduce ReAct','No. It is a deterministic model-tool planner with structured rationale. ReAct is related methodological context, not a claimed LLM implementation or reproduced experiment.'),
    ('What bounds the new investigation','At most three model-tool calls, a twelve-second elapsed admission budget and five-second socket-I/O timeouts. These do not guarantee a hard real-time limit against hostile slow streaming.'),
    ('What was independently checked in the major study','All 675 reused holdout cases, 275 displayed candidate rechecks and 24 excluded-metadata mutations. Full-precision scores match independent frozen-checkpoint arithmetic exactly. These are software checks on internal evidence.'),
    ('What is the new referral workload','419 routine, 216 manual and 40 SIU reviews. Non-routine referral has TP40 FP216 FN0 TN419, precision 0.15625, recall 1.0 and F1 0.27027. This substantial false-referral workload is not improved classifier accuracy.'),
    ('What does the browser evidence digest prove','It checks the original canonical payload bytes and parsed contents before displaying a result. It detects local corruption or accidental mixing, not server identity, clinical truth or policy entailment. It is not a digital signature.'),
    ('What do TreeSHAP and empty empirical sets mean','Grouped raw-margin attributions reconstruct the model log-odds within declared rounding tolerance; they are not causal reasons. Empty sets remain empty and require manual review. Reused validation supplies no independent coverage guarantee.'),
    ('How are unavailable or changed sources handled','Invalid critical evidence returns no score; revoked authentication or changed model lineage aborts. A failed optional counterfactual recheck remains unverified and produces a partial human-review result. Editing input clears stale output and late or tampered responses are rejected.'),
    ]
    text=['# Viva Voce Preparation Guide','','Evidence review: '+DATE+'. Read the actual result JSON before quoting a new metric.','']
    for i,(q,a) in enumerate(qa,1):text.extend([f'## {i} {q}',a,''])
    content='\n'.join(text)
    for dest in [DEST]:
        dest.mkdir(parents=True,exist_ok=True);(dest/'VIVA_VOCE_PREPARATION_GUIDE.md').write_text(content,encoding='utf-8')
    diary=['# Project Logbook','','Evidence review: '+DATE,'','Historical dates below are a proposed reconstruction from the requested September-November timeline. They are not verified attendance, hours or completed milestones. Students must replace planned entries with genuine records.','','| Planned period | Proposed work | Evidence needed |','| --- | --- | --- |','| September weeks 1-2 | Problem definition and literature | Dated notes and supervisor feedback |','| September weeks 3-4 | Workbook audit and leakage safeguards | Notebook run and source hash |','| October weeks 1-2 | Classical models and shared splits | Training commands and artifacts |','| October weeks 3-4 | DL comparison and website integration | Checkpoints and API checks |','| November week 1 | Agentic traces and decision fallback | Actual provider and failure logs |','| November week 2 | Submission audit and viva preparation | Measured reports and rendered deliverables |','','## Recorded artifact evidence','','- 20 October 2026: the stored shared-experiment manifest records an internal 32-model run on Python 3.12.14. This is artifact metadata, not independently verified team attendance.','- 11 November 2026: this verification pass corrected unsupported clinical and savings claims, synchronized result tables with source artifacts, regenerated report sources, and added the viva guide. Current test outcomes are in the evaluation JSON rather than implied by this entry.','','## Proposed ownership from the supplied project brief','','| Student | Roll | Responsibility to confirm |','| --- | --- | --- |',*[f'| {a} | {b} | {c} |' for a,b,c in AUTHORS],'','Actual hours, meeting dates, adviser approvals and signatures remain blank until confirmed by the people involved.']
    diary.extend(['','## Major-project verification on 4 December 2026','','The current code adds bounded evidence investigation, verified model explanations, browser proof checks and a repeated 675-case/275-recheck study. The current result receipts record software checks and capacity observations. This is a dated verification record, not evidence of student attendance or institutional approval. Historical schedules and genuine sign-off remain separate.'])
    for dest in [DEST]:
        dest.mkdir(parents=True,exist_ok=True);(dest/'PROJECT_LOGBOOK.md').write_text('\n'.join(diary),encoding='utf-8')
    return len(qa)


if __name__=='__main__':
    print(project_report());research_word();print(f'Viva questions: {viva_material()}')
