---
title: Run the local research portal demo
description: Start the research portal and compare all four approaches on a synthetic claim.
quadrant: tutorial
audience: [auditor, developer, evaluator]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-12
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [submission/START_DEMO.ps1, Approch-1/scripts/run_webapp.py, Approch-1/webapp/app.py, Approch-1/webapp/templates/workspaces.html, Approch-1/webapp/static/workspaces.js]
---

# Run the local research portal demo

Use the research portal to compare six classical models, five PyTorch models, Agent K, and the Decision Model on the same synthetic claim. The steps below use a local Agent K summary and local review rules, so you can run the evaluation without cloud credentials.

## Start the portal

From the project root in PowerShell, install the portal's Python dependencies if needed. Use the same Python environment for installation and launch.

```powershell
python -m pip install -r Approch-1/requirements.txt
.\submission\START_DEMO.ps1 -Production
```

`-Production` binds the portal to `127.0.0.1` and disables demo sign-in. Keep the PowerShell window open while you use the portal. If you also need the React dashboard, follow the [multi-service setup](getting-started.md).

In a second PowerShell window, check the portal's health.

```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/health
```

Expect `status` to be `online`, `preprocessor_ready` and `database_connected` to be `True`, and `models_loaded` to list six classical models. The Model Lab run below checks that the PyTorch models and both review stages also return results. If the health request fails, check the launcher output for the bind address, port, or startup error. If the response is `degraded`, check which classical checkpoints are missing from `models_loaded`.

## Evaluate a synthetic claim

1. Open the [research portal](http://127.0.0.1:8001/). Choose **Create Account**, enter reviewer details, and create the account. Then sign in with **Sign In to Account**.
2. Open the [Gemini Model Lab](http://127.0.0.1:8001/?workspace=gemini). Under **Demo scenario**, choose **Routine pediatric visit**.
3. Set **Agent K summary** to **Local evidence summary** and **Decision provider** to **Local review rules**. Click **Run all approaches**.
4. Check that **Checkpoint scores** contains 11 rows. Read the **Agent K** card for its review route and fused score, then read the **Decision Model** card for the verdict and source. Open **Execution logs** to see which stages ran and how long they took.
5. Repeat with **High-amount inpatient claim**. Compare the model scores and review outputs under **Recent lab runs**. Treat the outputs as evidence for human review of the synthetic cases.

## Open the submission materials

Open the [Submission Library](http://127.0.0.1:8001/?workspace=library&doc=paper) to view the research paper, defense presentation, or project report. Use **Previous** and **Next** to navigate pages or slides. Press `Ctrl+C` in the launcher window when you finish.

## Continue in the portal

- Compare evidence scopes and retrieve the Decision Model audit for a claim. [Review a saved claim](../how-to/ai/review-saved-claim.md)
- Score a benchmark portfolio or synthetic spreadsheet and export the results. [Run batch triage](../how-to/ai/run-batch-triage.md)

**Evidence**

- Launch flags, Python dependencies, and bind defaults. [Launcher](../../submission/START_DEMO.ps1), [portal requirements](../../Approch-1/requirements.txt), [portal runner](../../Approch-1/scripts/run_webapp.py), [portal configuration](../../Approch-1/src/config.py)
- Health response, scenario labels, account form, and workspace controls. [Portal API](../../Approch-1/webapp/app.py), [portal template](../../Approch-1/webapp/templates/index.html), [workspace templates](../../Approch-1/webapp/templates/workspaces.html), [workspace JavaScript](../../Approch-1/webapp/static/workspaces.js)
- Recorded local demo results and evaluation scope. [Demo verification notes](../../submission/deliverables/IMPROVEMENTS.md)
