---
title: Run batch triage in the research portal
description: Score the benchmark portfolio or a synthetic spreadsheet and export the triage results.
quadrant: how-to
audience: [auditor, evaluator, developer]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-12
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [Approch-1/webapp/app.py, Approch-1/webapp/templates/index.html, Approch-1/src/preprocessor.py]
---

# Run batch triage in the research portal

Start the portal and sign in as described in the [local demo tutorial](../../tutorials/run-local-portal-demo.md). Batch triage uses the loaded classical checkpoints to score each row in one request. Use the built-in benchmark or a spreadsheet of synthetic claims.

## Evaluate the benchmark portfolio

1. Open **Batch Triage Service**, then select **Evaluate 20 Benchmark Cases**. The built-in portfolio draws up to 10 examples per label from the benchmark records in the portal database.
2. Check **Total Claims Processed** and the row-level consensus score and review recommendation. Keep **All** selected when looking for high-risk rows. The **High-Risk Review** filter looks for a legacy verdict value and can show an empty table even when high-risk rows exist.
3. Select **Export Adjudication Report (CSV)** to download the whole batch, including row references, scores, verdicts, flags, and benchmark labels. The export includes every result regardless of the on-screen filter.

If the benchmark button returns an empty-batch error, check that the portal is using the supplied benchmark database. A fresh ledger can accept a synthetic upload without benchmark records.

## Upload a synthetic portfolio

Save the example as `synthetic-claims.csv`. Use the exact headers and ISO dates. Omit `ClaimStatus`, claim labels, and descriptive identifiers such as `ClaimID`, `PatientID`, and `ProviderID` from the spreadsheet.

```csv
PatientAge,PatientGender,PatientIncome,PatientMaritalStatus,PatientEmploymentStatus,ProviderSpecialty,ClaimType,ClaimSubmissionMethod,ClaimAmount,ClaimDate,Cluster
45,F,55000,Married,Employed,Cardiology,Routine,Online,220,2024-03-15,1
54,M,32000,Married,Employed,Orthopedics,Inpatient,Paper,9200,2024-04-12,2
```

In **Batch Triage Service**, choose **Upload Claims CSV / Excel** and select the file. The portal accepts `.csv` and `.xlsx` uploads up to 10 MB, with at most 1,000 claim rows. If validation fails, check the header spelling, date, and category values. An invalid claim can stop the batch and return its one-based row number in the API response. [Research portal API reference](../../reference/api/approach1-hub.md)

## Read the results

| Unrounded consensus score | Review recommendation |
| --- | --- |
| Below 25% | **Approved**, a low-risk recommendation that still requires reviewer confirmation |
| At least 25% and below 65% | **Manual Audit** in the portal, `MANUAL REVIEW` in the CSV |
| At least 65% | **High-Risk Review** |

The portal displays rounded scores. **Fraud Exposure Flagged** is a simulation that adds the full billed amount for high-risk rows and half the billed amount for manual-review rows. To compare all four approaches on one synthetic claim, use the [Gemini Model Lab walkthrough](../../tutorials/run-local-portal-demo.md#evaluate-a-synthetic-claim).

**Evidence**

- Batch routes, input limits, consensus thresholds, and simulated exposure. [Portal API](../../../Approch-1/webapp/app.py), [batch preprocessing](../../../Approch-1/src/preprocessor.py)
- Portal controls, verdict filter, and full-batch CSV export. [Portal template](../../../Approch-1/webapp/templates/index.html)
