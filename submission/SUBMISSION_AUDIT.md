# Current major-project verification, 4 December 2026

Read [CURRENT_SUBMISSION.md](CURRENT_SUBMISSION.md) for current measured results, deliverables and limitations. Current receipts supersede stale mutable claims; the historical review below remains intact.

---

# Submission verification, 1 December 2026

The revised paper and shareable source package are supported by the checks below.
The source data and local secrets remain on the workstation. This preparation
does not publish the repository or upload claim records to an external service.

## Submission preparation

The research manuscript was rebuilt from verified aggregate evidence as a
five-page IEEE-style PDF, synchronized LaTeX, structured content JSON and a
nine-page editable Word document. Two new figures use the saved prediction
scores and verified regime results. All fourteen rendered PDF/Word pages were
visually inspected. The Word narrative and every table cell were compared with
the canonical content; the document contains five tables and two figures.

The existing Word renderer was corrected to normalize mixed path separators
before calling native Word. All text bounds in the rendered documents stay
inside the page. The two submitted PDF copies are byte-identical.

The packaging script now applies shared private-path rules, scans included
content and nested compressed documents for recognized secrets, verifies ZIP
integrity and SHA-256 payload hashes, and includes every protected document.
An extraction test runs all sixteen laboratory model/scenario combinations on
two fabricated inputs without the raw workbook, local databases or split arrays.
It then restores authorized private inputs in the ignored test copy and repeats
the 32-checkpoint research audit without fitting or changing a binary artifact.
The final ZIP receipt and checksum remain outside the ZIP to avoid self-reference.

The primary project report and 18-slide defense now use the same verified
conclusions. The report adds thirteen original replay rows, eight modern seed
and ensemble rows, error counts and paired uncertainty. The defense removes
stale metric combinations, unsupported monetary/compliance claims and unverified
calibration statements. Provider checks are labelled archived. Old technical/MINI
reports and immutable baseline documentation remain dated records; their presence
does not endorse every historical claim. Current report/deck hashes and preview
hashes are checked by `results/report_presentation_verification.json`.

## Sensitive files and Git ignores

The release scan passed with no recognized secrets in Git-visible files. All
318 identified private local files were covered by ignore rules at the scan.
The scanner's report records its exact run date and counts; counts can grow as
local tests create additional ignored artifacts.

Exclusions cover local environments, provider keys, private certificates and
credential files, browser state, local account databases and sidecars, dossiers,
uploads, agent history, logs, raw workbooks, row-level predictions and split
arrays/manifests. These files were left in place for local use. There were no
existing Git commits, so no history rewrite or removal of tracked data was needed.
No secret values are printed in audit output. The laboratory examples now use
fabricated values rather than copying individual source rows.

The scan recognizes specific provider-key formats and private-key headers, checks
private filenames and known data locations, inspects compressed documents and
extracts PDF text. It is a bounded release check, not proof that arbitrary PII or
an unknown secret format cannot exist. Model weights and aggregate charts remain
included for academic examination; no privacy certification is claimed.

## Documentation prompt and preservation

`DOCUMENTATION_PROMPT.txt` supplies an evidence-first editing workflow covering
the architecture, feature exclusions, exact metric provenance, retrospective
evaluation, modern literature, Diataxis documentation and release checks.
`SUBMISSION_GUIDE.md` supplies run, restore, verify and package instructions.
`docs/how-to/submit-verified-project.md` links the submission workflow into the
production documentation tree.

All 148 files hashed at the start of this task—147 files under `documentation/`
and `SUBMISSION_VERIFICATION_REPORT.md`—remain byte-identical. The existing guard
also passes: all 145 baseline manifest entries exist. It reports 144 matching
baseline hashes and one pre-existing hash difference, which was present before
this task and was not changed. The strict before/after snapshot is stronger than
the guard, which permits changed hashes. The report/viva generator was corrected
so future runs no longer write into the protected baseline tree.

## Research-paper verification

| Check | Observed result | Evidence |
| --- | --- | --- |
| Workbook identity | SHA-256 matches historical training source; 4,500 rows, 270 fraud labels | `results/research_verification.json` |
| Shared benchmark | 32 checkpoints, all 128 metric rows reproduced | `results/research_verification.json` |
| Shortcut diagnostic | A depth-two amount/income rule fits all 4,500 labels; independently confirmed as an in-sample diagnostic | `results/research_supplement_verification.json` |
| Supplementary classical experiment | 25 outer folds, 17 configurations and 425 in-memory fits; aggregate arithmetic independently checked | `results/research_audit.json`, `results/research_cv_folds.csv` |
| Modern supplementary experiment | Six TabM checkpoints, three fixed seeds, intake and temporal regimes; sixteen validation/test rows independently reproduced | `results/modern_baseline.json`, `results/modern_verification.json` |
| Leakage and split checks | Forbidden features excluded; disjoint complete splits; arrays match raw rows; train-only preprocessing; whole-date temporal boundaries | `scripts/audit_research_results.py` |
| Threshold/model selection | Validation-only policies reconstructed for all models; selected intake Random Forest confirmed | `results/selection.json`, `results/research_verification.json` |
| Independent ranking metrics | Rank-sum ROC AUC and tied-score stepwise AP agree with stored metrics | `scripts/audit_research_results.py` |
| Legacy replay | All 675 held-out rows scored through eleven learned checkpoints, Agent K and local decision rules; F1 values agree with the archived replay | `results/workbook_replay_current.json` |
| Feature regimes | Baseline 29, intake 28, no-amount 27, temporal 28 encoded features | Serialized `models/*/contract.json` |
| Selected intake outcome | TP=39, FP=0, FN=1, TN=635; F1=0.9873; AP=1.0000; recall=0.9750, exact 95% interval 0.8684–0.9994 | `results/research_verification.json` |
| Negative result | Legacy Autoencoder: TP=1, FP=26, FN=39; F1=0.0299 | `results/workbook_replay_current.json` |
| Local referral policy | Combined handoff: TP=40, FP=179, FN=0, TN=456; referral F1=0.3089 | `results/workbook_replay_current.json` |

The paper corrects unsupported currency labels, separates legacy checkpoints
from the shared experiment, distinguishes score decisions from review routes,
and retains the failed Autoencoder. The authors' official TabM implementation
is measured with train-only piecewise-linear embeddings, independent member
losses, mean member probabilities, validation AP early stopping and validation F1
thresholds. All three seeds and their predeclared probability ensemble are kept.
TabPFN remains an unmeasured modern comparator.

The independent shortcut check reproduces zero errors with PatientIncome at or
below 52,776.375 and ClaimAmount above 7,462.89990234375. The tree was fitted and
evaluated on the full workbook, so this is not held-out rule performance or
proof of a synthetic generator. It materially limits the interpretation of high
internal scores. The supplementary audit's cost calculations are assumption-based
simulations, its conformal-style coverage is empirical after validation reuse,
and subgroup gaps do not establish fairness. The experimental operations router
is not mounted; its parameters do not change deployed model selection.

The TabM seed ensemble has intake TP=40, FP=3, FN=0, F1=0.9639 and AP=1.0000.
Its F1 difference from the same-regime Random Forest is -0.0235 with paired
stratified 95% bootstrap interval [-0.0698, 0.0256]. Temporal TabM has TP=36,
FP=0, FN=1 and F1=0.9863, compared with Random Forest F1=1.0000. Its F1
difference is -0.0137, interval [-0.0423, 0.0000]. These conditional intervals
keep models, thresholds and class counts fixed; they do not include external
domain uncertainty. The small CPU configuration is not the full published
TabM tuning study. It does not replace the deployed model based on reused tests.

Numerical dependencies are hash-pinned in `Approch-2-DL/requirements-modern.txt`.
`modern_protocol.json` was saved before training and test scoring. Verification
also checks train-only embedding bins, raw-to-array agreement, checkpoint hashes,
result-file identity and preservation of pre-existing models. New checkpoints
were trained only through the documented script under Approach 2.

Clinical provenance and Cluster construction are unverified. The test set has
been inspected in earlier work. One workbook and forty random-test fraud labels
do not establish external state-of-the-art performance. No financial savings,
clinical effectiveness, legal compliance or operational deployment claim is made.
Cloud telemetry remains historical; this preparation did not refresh provider
availability with external calls. Timing from the current replay shared the
workstation with other checks and is labelled accordingly.

## Executed software checks

| Command/check | Result |
| --- | --- |
| `python tests/e2e/run_all_e2e.py` | 173/173 passed, zero skipped |
| Adversarial model/API suite | 35/35 passed after the non-finite JSON fix |
| Target-leakage firewall suite | 15/15 passed |
| Adversarial leakage firewall suite | 16/16 passed |
| Release privacy regression suite | 5/5 passed |
| Modern baseline semantic suite | 5/5 passed; category decoding/rejection and probability aggregation checked |
| Modern checkpoint replay | Six checkpoints and sixteen validation/test metric rows passed |
| `python submission/scripts/verify.py` | 128 metric rows, 32 API predictions, four negative-input checks and five static routes passed |
| Frontend production build | TypeScript and Vite passed |
| Gateway build | TypeScript passed |
| Nine-tab Chrome suite | Passed; zero console errors; six checked APIs returned HTTP 200; fifteen local captures |
| Documentation preservation guard | Passed, zero missing baseline entries |
| Documentation freshness | Zero problems |
| Configuration coverage | Zero undocumented variables out of 49 |
| Release content scan | Passed; no recognized secret findings |
| Clean archive extraction | 32 data-free API predictions and two static routes passed; authorized reproduction passed |

The adversarial suite originally contained a passing test that demonstrated a
server crash on unquoted `NaN`. The submission API now returns JSON-safe HTTP 422
validation details without rejected claim values. The regression requires clean
rejection for `NaN`, `Infinity` and `-Infinity` instead of expecting the crash.

Port 8000 was occupied by an unrelated application. Browser verification used
this project's ML service on 18000 with `ML_SERVICE_URL` overridden in the test
gateway; the unrelated application was not stopped or changed. Other test
services used their documented ports. Browser activity used a copied local
ledger and empty provider-key environment variables.

Machine-readable evidence is in `results/research_verification.json`,
`results/workbook_replay_current.json`, `results/verification.json`,
`results/modern_baseline.json`, `results/modern_verification.json`,
`results/browser_submission_check.json`, `results/security_audit.json`,
`results/document_verification.json` and `../tests/e2e/test_results.json`.
Current report/deck review: `results/report_presentation_verification.json`.
The final archive receipt is `results/portable_package_check.json`, and its
checksum is `results/release_checksum.json`.
