---
title: Review a saved claim in the research portal
description: Run a follow-up on a saved synthetic claim and retrieve its latest decision, execution log, and dossier.
quadrant: how-to
audience: [auditor, evaluator, developer]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-12
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [Approch-1/webapp/app.py, Approch-1/webapp/static/workspaces.js, Approch-1/webapp/templates/index.html, Approch-1/src/database.py, Approch-1/src/dossier_generator.py]
---

# Review a saved claim in the research portal

Sign in and run a synthetic claim in the [Gemini Model Lab](../../tutorials/run-local-portal-demo.md#evaluate-a-synthetic-claim). Keep the lab open for the follow-up and note the claim reference shown when the run completes.

## Add a Decision Model follow-up

1. Keep **Decision provider** set to **Local review rules**. In **Ask a follow-up about this claim**, select an **Evidence** scope.

   | Scope | Evidence the portal computes |
   | --- | --- |
   | **ML and explanation** | Classical model scores and feature attribution |
   | **ML, DL and Agent K** | The measured investigation, including classical and PyTorch scores and Agent K signals |

2. Click **Run custom decision**. Look for **saved to claim #** followed by the claim ID. To compare scopes, record the first result, switch scope, and run again. Both answers attach to the same claim. The history screen displays the latest decision audit.

3. If you refresh the lab, you can retrieve the saved evaluation from **My Answers**. To run another follow-up from the lab after a refresh, run the synthetic scenario again to start a new saved evaluation.

## Find the saved evidence

1. Open **My Answers** in the portal header and find the same claim reference under **Submitted Claim Evaluations & All Model Verdicts**.
2. Read the recorded model scores, Decision Model source, and **Execution log**. After a follow-up, this log describes the latest Decision Model run.
3. Select **Dossier PDF** to download the claim profile and model evaluation summary. Use **My Answers** for the current verdict and decision details. If the PDF displays `PENDING` despite a saved verdict, use the ledger entry to confirm the result.

Submitted claim details are available to the account that created the claim. The [portal API reference](../../reference/api/approach1-hub.md#saved-claim-routes) lists the corresponding history, log, and PDF routes.

**Evidence**

- Evidence scopes, same-claim validation, and stored audit lookup. [Portal API](../../../Approch-1/webapp/app.py), [database queries](../../../Approch-1/src/database.py)
- Lab follow-up state, history display, and PDF output. [Workspace JavaScript](../../../Approch-1/webapp/static/workspaces.js), [portal template](../../../Approch-1/webapp/templates/index.html), [dossier generator](../../../Approch-1/src/dossier_generator.py)
