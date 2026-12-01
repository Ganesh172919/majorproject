---
title: Submit the verified project package
description: Build the academic source archive from verified model evidence while excluding private local files.
quadrant: how-to
audience: [developer, contributor, auditor]
owner: "@student-lead-or-adviser"
status: reviewed
last_reviewed: 2026-12-01
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [submission/scripts/package_submission.py, submission/scripts/audit_research_results.py, submission/scripts/submission_policy.py]
---

# Submit the verified project package

Use the [submission guide](../../submission/SUBMISSION_GUIDE.md) for installation,
authorized workbook restoration, reproduction commands and artifact selection.
The [submission audit](../../submission/SUBMISSION_AUDIT.md) records executed
checks. The [documentation prompt](../../submission/DOCUMENTATION_PROMPT.txt)
instructs future editors to maintain evidence lineage and protected documentation.

From the repository root, with authorized data present locally:

```powershell
python submission/scripts/audit_research_results.py
python submission/scripts/verify.py
python -m unittest discover -s tests/submission -p "test_*.py" -v
python submission/scripts/verify_documents.py --reviewed
python submission/scripts/verify_report_presentation.py --reviewed
python submission/scripts/audit_release_security.py
python submission/scripts/package_submission.py
```

The package builder fails on a missing required artifact or a recognized secret
in included content, checks nested compressed documents, excludes private
paths, and verifies compressed payload hashes. The source workbook, row-level
predictions, local accounts and credential files are excluded. Supply authorized
data separately if a reviewer needs to repeat the full benchmark.

The supplementary TabM study adds six checkpoints and fixed-seed comparisons
without changing deployed model selection. After installing the hash-pinned
optional dependencies and restoring authorized private arrays, replay it with
`python Approch-2-DL/scripts/train_modern_baseline.py --verify-only`. Every seed,
ensemble threshold and paired uncertainty interval remains in the modern result
report, including results that trail the existing Random Forest.

Use `--reviewed` only after inspecting every final report/paper page and every
defense slide. The package gate checks the current report, defense, all previews
and their aggregate evidence hashes before release.

The existing documentation preservation guard checks for missing files. Use the
strict before/after hashes recorded by the submission audit to verify that no
protected file was rewritten during this preparation. The original documents
remain historical records when their claims differ from the revised paper.

**Evidence:** `submission/scripts/package_submission.py`,
`submission/scripts/submission_policy.py`, `submission/scripts/audit_research_results.py`,
`submission/results/research_verification.json`, `submission/results/security_audit.json`.
