# IEEE conference submission preparation

Prepared 4 December 2026 for the user's selected **IEEE conference** target. The specific conference and track remain unspecified. This is a prepared research package for author review, not an accepted, uploaded or certified paper.

## Completed local preparation

- Focused methods manuscript: *Auditable Claim-Review Agents: Matched Policy Ablations and Explanation-Integrity Stress Tests*. PDF, editable Word and canonical IEEEtran source share the same measured content.
- Eight policies on 675 validation and 675 reused test cases, six paired component contrasts, 2,000 class-stratified paired bootstrap replicates per contrast and fifteen designed evidence-fault families. Independent aggregate checks and data-free negative controls accompany the results.
- Explicitly retained false referrals, accepted coherent corruptions, stage eligibility, the simple label shortcut, unknown data origin and prior test inspection. No external SOTA, clinical accuracy, authenticated reasoning or savings claim.
- Two figures have 600-dpi PNG and vector PDF/SVG sources. Local PDF checks require embedded fonts and page geometry. They do not certify IEEE PDF eXpress compatibility.
- Raw workbook rows, case-level scores, account databases, credentials, local logs and caches remain ignored and excluded from the archive. Aggregate receipts, code and frozen checkpoints support separately authorized reproduction.
- The acknowledgment identifies OpenAI Codex assistance in manuscript drafting, analysis/test code and figure code. It does not assert that the listed authors have reviewed or approved the generated draft.

## Items requiring real author or institutional evidence

| Item | Current status and required action |
|---|---|
| Conference and track | Select the actual venue and use its current author kit, deadline, page limit, reference rules and anonymity requirements. No venue fit or acceptance is guaranteed. |
| Authorship and affiliation | Every listed person must confirm contribution, name order, affiliation, contact information and final approval. The adviser attribution comes from the supplied project brief. No signatures or endorsements were invented. |
| Source permissions | Workbook origin, label adjudication, currency and redistribution rights remain undocumented. Resolve lawful research use and a reviewer-access arrangement before submission. Public national aggregates do not resolve this gap. |
| Ethics statement | Obtain the actual institution's determination if required. No IRB approval, exemption, consent waiver or clinical authenticity is asserted. Do not infer exemption from local de-identification or ignored files. |
| Funding and interests | Obtain factual funding and conflict declarations from all authors. No declaration was fabricated. |
| Independent review | Authors must independently check code, primary citations, computations, limitations and text, including AI-assisted material. The agent's checks do not substitute for author accountability or peer review. |
| Final conference formatting | Compile the IEEEtran source in the selected venue's supported environment and apply its exact template. The current PDF is IEEE-style ReportLab output; LaTeX source compilation was not verified on this PC. |
| Final delivery | Use the venue's PDF eXpress workflow if required. Complete copyright, originality and simultaneous-submission declarations only with actual author authorization. No submission or external upload has occurred. |

IEEE's official [paper structure guidance](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/structure-your-paper/) calls for a single-paragraph abstract of at most 250 words. The local content verifier checks 150-250 words. Use the actual venue's [authoring template requirements](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/) for final formatting.

IEEE's [submission policy](https://conferences.ieeeauthorcenter.ieee.org/author-ethics/guidelines-and-policies/submission-policies/) requires disclosure of AI-generated content in the acknowledgment and author responsibility for accuracy. The included disclosure describes assistance observed in this work; the authors should confirm its completeness for their final version. [IEEE reproducibility guidance](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/research-reproducibility/) provides context for the executable protocol and evidence bundle.

## Reproduction

```powershell
# No private workbook needed for these numerical/fault controls:
python -m unittest discover -s tests/research -p test_publication_study.py

# Existing authorized workbook required; no retraining or cloud call:
python scripts/verify/publication_study.py --verify-only
python scripts/verify/verify_publication_study.py

# Final ZIP extraction, private-input restore and complete local research replay:
python submission/scripts/verify_portable_package.py --reproduce --modern --supplement
```

Read [CURRENT_SUBMISSION.md](CURRENT_SUBMISSION.md), [publication results](results/publication_study.json) and the [independent arithmetic receipt](results/publication_study_verification.json). Final archive reproduction and checksum receipts are external to the ZIP to avoid a self-referential checksum.
