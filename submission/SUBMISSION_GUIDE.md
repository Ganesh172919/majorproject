# Project submission, verified 1 December 2026

Start with `deliverables/IEEE_RESEARCH_PAPER.pdf` or its editable companion,
`deliverables/Research_Paper.docx`. Both use the same verified content, tables and
figures. `DOCUMENTATION_PROMPT.txt` is the reusable documentation instruction.
`SUBMISSION_AUDIT.md` records the executed checks and remaining limits.

Read `deliverables/RESEARCH_AUDIT.md` alongside the headline results. A post-hoc
depth-two amount/income rule fits every observed workbook label. The finding is
independently reproduced; it is an in-sample shortcut diagnostic, not proof of
synthetic origin or general clinical fraud detection. The supplementary 25-fold
classical study is separate from the frozen model and TabM comparisons. Its
assumed-cost simulations, empirical conformal-style coverage and descriptive
subgroup gaps do not establish savings, coverage guarantees or fairness.

## What to submit

`deliverables/Submission_Package.zip` is the shareable source and demonstration
package. Its embedded `submission/results/package_manifest.json` lists SHA-256
hashes for every payload file. The archive is checked after compression.

It contains separate classical ML, PyTorch, standalone agentic, gateway and
frontend components, the standalone laboratory, model contracts and checkpoints,
aggregate results, the revised paper and the immutable baseline documentation.
The current `Project_Report.docx`, its `PROJECT_REPORT.pdf` rendering and the
18-slide `Defense_Presentation.pptx` use the verified results, including all three
TabM seeds and paired uncertainty. Older technical/MINI reports and historical
verification documents remain dated records. Use the current paper, project
report, defense and audit for the verified conclusions. The baseline documents
have deliberately not been rewritten.

Local `.env` files, private keys, credential/session files, account databases,
dossiers, uploads, agent history, logs, raw claim workbooks, row-level prediction
files and split arrays/manifests are excluded. Files stay available locally and
are ignored by Git. No remote repository was changed, and no commit was created.
Model checkpoints and aggregate figures are research artifacts, not an assertion
of privacy certification. The release scanner checks recognized key formats,
filenames, compressed documents and PDF text; it cannot prove absence of arbitrary
PII or arbitrary secret formats.

## Run the shareable demonstration

Use a compatible Python environment and the dependency files supplied with the
project. The shared training lock describes the historical Python 3.12.14 run;
the verification report records the Python 3.15 environment actually checked.
Do not silently substitute a new training runtime for the historical manifest.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r submission/requirements.txt
python submission/scripts/serve.py
```

Open `http://127.0.0.1:8080`. This laboratory serves the packaged models and
browser assets and accepts manually entered claims without the raw workbook or
cloud credentials. Its two example inputs are fabricated demonstration values,
not clinical records or independently labelled validation cases.

The larger portal is launched with:

```powershell
python -m pip install -r Approch-1/requirements.txt
.\submission\START_DEMO.ps1
```

Open `http://127.0.0.1:8001`. The launcher starts this portal. Its
`-IncludeLegacyStack` option prints the additional service commands; it does not
start the whole React stack automatically. Workbook-backed exploration, seeding
and train-only retrieval need the authorized source and local preprocessing
artifacts described below. Optional components can degrade when those inputs
are absent. Use :8080 for the data-free submission demonstration.

## Restore authorized data for exact reproduction

Obtain the original workbook through the institution's approved channel and keep
it local as `Health Insurance Fraud Claims.xlsx`. No source-data redistribution
permission has been inferred. Required SHA-256:

```text
952b6e23c9845b9086994c08bc81323575968c318f845ea69e3b9609614b6a45
```

The existing local checkout already contains the data and saved arrays. For a
clean extraction, regenerate arrays without retraining a model:

```powershell
python submission/scripts/restore_private_inputs.py
python submission/scripts/audit_research_results.py
python submission/scripts/verify.py
```

To restore the legacy 29-feature arrays and local raw copy as well, run
`python submission/scripts/restore_private_inputs.py --legacy` in the reproduction copy.
`run_pipeline.py` retrains and replaces shared experiment artifacts; do not use it
as a shortcut to restore arrays for the submitted checkpoints.

## Verified research interpretation

The source has 4,500 rows and 270 fraud labels. The shared benchmark has eight
model families in four regimes, giving 32 checkpoints and 128 metric rows. The
validation-selected intake Random Forest detects 39 of 40 held-out fraud labels
with zero false positives: precision 1.0000, recall 0.9750, F1 0.9873 and AP 1.0000.
Its exact 95% recall interval is 0.8684–0.9994. The legacy eleven-checkpoint replay
is a separate experiment; its XGBoost has TP=40, FP=1, FN=0 and F1=0.9877.

Clinical provenance and Cluster construction are unknown, and the historical
test set has been inspected before. These are retrospective internal estimates.
The modern TabM method is also measured in a supplementary, predeclared study
using three training seeds and the existing intake and temporal partitions.
Its seed ensemble has intake F1 0.9639 and temporal F1 0.9863; the corresponding
Random Forest values are 0.9873 and 1.0000. Every seed, its validation-selected
threshold, Brier score and paired bootstrap interval is retained in
`results/modern_baseline.json`. The deployed model selection is unchanged.
TabPFN remains a future comparator. This submission does not establish state-of-the-art
external performance, clinical validity, financial savings or deployment readiness.

## Verification and rebuild

To replay the supplementary modern results after restoring private inputs, use
an existing PyTorch environment and install the exact hash-verified packages:

```powershell
python -m pip install --no-deps --require-hashes -r Approch-2-DL/requirements-modern.txt
python Approch-2-DL/scripts/train_modern_baseline.py --verify-only
```

`train_modern_baseline.py` without `--verify-only` creates a new experiment only
when its modern checkpoint directory is empty. It refuses to overwrite existing
modern checkpoints and preserves all original models. The fixed protocol uses
three seeds, train-only embedding bins, validation AP early stopping and
validation F1 thresholds. Test results are not used to tune its architecture.

```powershell
python scripts/docs/check-no-deletions.py
python scripts/docs/doc-freshness.py
python scripts/docs/check-config-coverage.py
python submission/scripts/audit_research_results.py
python submission/scripts/verify.py
python tests/e2e/run_all_e2e.py
python -m unittest discover -s tests/adversarial -p "test_*.py" -v
python -m unittest discover -s tests/submission -p "test_*.py" -v
npm --prefix frontend ci
npm --prefix frontend run build
npm --prefix backend/node-api ci
npm --prefix backend/node-api run build
```

With the React stack and portal running locally, run
`python Approch-1/scripts/browser_verify_complete_suite.py`. Override
`EVIDENCE_DIR` to a local ignored directory. Test cloud failures using empty
provider-key environment variables; archive cloud telemetry separately by date.

For document creation and archive validation, install the additional authoring
dependencies, then use the evidence-based builders:

```powershell
python -m pip install reportlab python-docx pillow pymupdf matplotlib
python Approch-1/paper/make_verified_figures.py
python Approch-1/scripts/generate_paper_pdf.py
pwsh -File submission/scripts/render_word.ps1 -FileName Research_Paper
```

Inspect every PDF and rendered Word page, then record that review and build:

```powershell
python submission/scripts/verify_documents.py --reviewed
python submission/scripts/verify_report_presentation.py --reviewed
python submission/scripts/verify_research_supplement.py
python submission/scripts/audit_release_security.py
python submission/scripts/package_submission.py
python submission/scripts/verify_portable_package.py --reproduce --modern --supplement
```

Render and inspect the revised Word and PDF pages before distribution. The
research figures have a separate provenance manifest. The final archive checksum
is supplied in `submission/results/release_checksum.json` outside the ZIP to
avoid a self-referential checksum.

The report builder is `submission/scripts/build_documents.py` (`project_report`);
render it with `render_word.ps1 -FileName Project_Report` and mirror that rendering
to `deliverables/PROJECT_REPORT.pdf`. `refresh_presentation.mjs` edits the existing
defense through the bundled Artifact Tool and writes a validated draft in the
ignored build directory. After inspecting every slide, copy the final deck into
`deliverables`, regenerate previews with `render_library_slides.mjs`, and rerun
the report/presentation verification. Runtime paths are supplied through
`RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON` and `PRESENTATION_SKILL_DIR`.

`python submission/scripts/research_audit.py` repeats all 425 in-memory classical
fits and the temporal/calibration diagnostics without replacing a saved model.
The Claim Intelligence/operations extension is experimental and its router is
not mounted by the current webapp. It is outside the current endpoint coverage.

Evidence: `submission/results/research_verification.json`,
`submission/results/workbook_replay_current.json`, `tests/e2e/test_results.json`,
`submission/results/security_audit.json`, `submission/START_DEMO.ps1`, and
`submission/scripts/package_submission.py`.
