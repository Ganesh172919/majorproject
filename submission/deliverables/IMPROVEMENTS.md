# Demo improvements and verification

The portal runs at http://127.0.0.1:8001/. From the project root, run `./submission/START_DEMO.ps1 -Production` in PowerShell to start it in account-only mode. Use `-IncludeLegacyStack` to print the optional service commands. Create a reviewer account and sign in before running a claim.

## What changed

- The Gemini Model Lab compares six classical checkpoints and five PyTorch checkpoints on the same demo claim. Gemini 3.5 Flash-Lite summarizes Agent K's measured evidence. The investigation route stays fixed through Gemini, Groq and local narration.
- Decision Studio offers Respan Span-01 Lite and Parallel Decisions Fast, both free OpenRouter variants. Select quick ML or full investigation evidence and ask about screening, disagreement or missing evidence. Automatic mode tries Respan and then Parallel. A named selection falls back to local rules if its model is unavailable.
- OpenRouter receives aggregate scores and counts. The model's typed answer can add a manual review referral when the screening score reaches the study cutoff. It cannot lower an existing referral. The execution boxes show the model, actual HTTP status, elapsed time, cooldown and fallback.
- The Submission Library previews the 10-page IEEE paper, 18-slide defense deck, reports and project statement. Benchmark bills and account-owned dossiers open inside the same viewer. Word previews show headings, text and tables. The paper's conclusion and 22 references are on page 10.
- Scenario names in the portal describe the claim. The evidence reports and paper identify the demo data as synthetic where it affects interpretation.
- The React dashboard now displays measured request timings. Its concurrent demo sends decision options only to the Decision route, which fixed HTTP 422 responses from the ML and DL endpoints.

## In-app browser results

An isolated reviewer account ran six demo cases. Each returned 11 scores and both review outputs. Local runs took 384 to 694 ms of server time in this session.

| Demo case | Agent K route | Local decision |
| --- | --- | --- |
| Routine pediatric visit | Routine | Approved |
| High-amount inpatient claim | SIU | Escalated to SIU |
| Adult with pediatric specialty | Manual | Approved |
| Zero amount and income | Routine | Flagged for investigation |
| Orthopedic billing anomaly | SIU | Escalated to SIU |
| Emergency neurology claim | Routine | Approved |

The Model Lab saved a follow-up against the same claim. The PyTorch lab ran eight baseline and intake checkpoints, the Agent K workbench exposed seven core tools, the matrix showed 32 rows, and the batch returned 20 rows. The in-site viewer opened BENCH-1001 and an account-owned dossier. On the same specialty-mismatch example, the two live models returned 48.09% and 28.41% for the disagreement question. Both runs retained the local recommendation.

## Live endpoints

The live API suite passed 45 checks across 12 scenarios. All 11 checkpoints returned differing scores across three inputs, and the direct service and gateway scores agreed. The separate Agentic service recorded all six stages. The portal integration suite passed 53 checks. The Decisions and Agent K transport suite passed 11 tests with simulated responses.

- **Decision Model.** Both exact free variants returned HTTP 200 through `/api/alpha/decisions`. Respan took 1.29 s and Parallel took 1.94 s in the final live API probes. Respan accepts the aggregate evidence as text. Parallel accepts it as a JSON object. A separate test recorded Respan HTTP 429, followed by Parallel in automatic mode and local rules for an exact Respan selection. [Parallel model](https://openrouter.ai/parallel/decisions-fast:free) · [Respan model](https://openrouter.ai/respan/span-01-lite:free)
- **Agent K.** Gemini returned schema-valid summaries on three claims through native `generateContent`, taking 1.82 to 2.20 s end to end in the final suite. Each response kept the measured route. The transport tests exercised Groq and local fallbacks.
- **Request cost.** Opening the selector uses the local allowlist. Each cloud request asks one typed question. The Decision scheduler uses a 10-second scheduling window with at most 4.5 seconds configured per attempt. Quick evidence avoids the DL and Agent K work. In one browser run, Agent K and Parallel took 1.91 s together, compared with 3.31 s for their two measured stage times added together.

## Model performance

The saved benchmark evaluated 675 held-out workbook claims with 40 fraud labels. These are the fixed-cutoff results for the checkpoints and local policies.

| Model | F1 | False referrals | Missed fraud labels |
| --- | ---: | ---: | ---: |
| Logistic Regression | .769 | 24 | 0 |
| Random Forest | .987 | 0 | 1 |
| XGBoost | .988 | 1 | 0 |
| SVM | .911 | 3 | 4 |
| Gradient Boosting | .988 | 1 | 0 |
| DenseMLP | .892 | 6 | 3 |
| PyTorch MLP | .907 | 7 | 1 |
| ResidualMLP | .861 | 5 | 6 |
| CNN1D | .909 | 8 | 0 |
| TabTransformer | .909 | 8 | 0 |
| Autoencoder | .030 | 26 | 39 |
| Agent K | .976 | 2 | 0 |
| Local Decision Rules | .356 | 145 | 0 |

The local Decision Rules flagged all 40 fraud labels but would add 145 false referrals on this split. The Autoencoder missed 39 fraud labels at its saved cutoff. The warmed held-out scoring pipeline took 103 ms at the median and 176 ms at p95. A separate HTTP load run completed 20 of 20 requests with six workers at 3.90 s p95.

Machine-readable results are in `Approch-1/evaluation/browser_validation.json`, `live_system_validation.json`, `webapp_validation.json`, `decision_provider_validation.json`, `cross_paradigm_validation.json` and `concurrency_stress_test_results.json` in the same directory.

## Reproduce the checks

- `python Approch-1/scripts/test_webapp_comprehensive.py` checks the portal, auth boundaries and actual checkpoints using an isolated database.
- `python Approch-1/scripts/test_openrouter.py` checks provider failure and fallback handling.
- `python Approch-1/scripts/test_live_server.py --account-only --legacy --live-llm` tests the running endpoints with demo examples. Set `--base` and `--gateway` to a test portal and its linked gateway to keep test accounts and claims out of the working ledger.
- `python Approch-1/scripts/cross_paradigm_validation.py --heldout-report Approch-1/evaluation/workbook_replay.json` replays the frozen holdout and writes the report displayed by Gemini Model Lab. Add `--workbook` to the live server command to compare eight held-out cases with direct checkpoint inference. Keep those workbook requests local.
- `python Approch-1/scripts/backup_ledger.py --restore-drill` takes an online SQLite snapshot, checks its integrity and restores it into a temporary database to compare five ledger tables.

## November 12 workbook replay and recovery check

The project workbook contains 4,500 claims, 270 fraud labels and zero missing cells. The replay reconstructed the 675-row test split with 40 fraud labels and checked the training-only retrieval index. The full warmed local pipeline took 74 ms at the median and 118 ms at p95 in this run. Cluster 1 contains 267 of the workbook's 270 fraud labels. For a new intake deployment, validate the 28-feature intake track on independent claims before relying on the benchmark results.

Gemini Model Lab shows each checkpoint filename and feature count alongside the current claim score. Its workbook panel displays all 13 model and policy rows. The 11 fitted checkpoints matched direct inference on eight held-out claims through the API, covering both labels across emergency, inpatient, outpatient and routine encounters. No workbook case was submitted to a cloud provider.

- Agent K's fused score had F1 .976 at 0.50. Its actual routes sent 557 cases to routine review, 88 to manual review and 30 to the special investigation unit. Together, the manual and SIU routes referred all 40 fraud labels and 78 legitimate claims. Local Decision Rules referred all 40 fraud labels and 145 legitimate claims.
- Live demo calls returned HTTP 200 from both named OpenRouter models and from Gemini on three scenarios. In one Gemini call a second configured key recovered a rejected request. Agent K uses Groq or a local evidence summary if Gemini cannot respond. A missing neural checkpoint leaves the other scores available and marks the affected evidence as degraded.
- Decision Studio and Gemini Model Lab let reviewers opt into the other supported cloud model when a selected model fails. Automatic mode tries Respan then Parallel. Local review rules remain available after cloud failure. The execution boxes record attempts and the answer source. Failure-path tests passed for both providers down, for the alternate cloud model and for Agent K narration fallback.
- The online ledger backup passed SQLite integrity checking and the isolated restore drill. The snapshot stays in the local backups directory. The submission archive excludes databases and backups.

The replay results are in `Approch-1/evaluation/workbook_replay.json`. The latest endpoint and browser checks are in `live_system_validation.json` and `browser_validation.json` in the same directory.

## Agent K reviewer handoff and research update

The unified evaluator, Gemini Model Lab and Decision Studio show the highest review priority recommended by Agent K or Decision support. The original route from each remains in the handoff and execution log. Quick Decision mode uses its ML evidence alone. The investigation mode adds Agent K and its checks. For the adult pediatric demo, the Decision route was routine and Agent K requested manual review. The handoff retained manual review and listed the encounter fields to verify.

Agent K derives these checks from measured rules, model disagreement, missing evidence and the peer-amount rescore. If training retrieval or the peer-amount tool fails, the affected box is marked degraded and the other available evidence is retained. Gemini narrates the measured investigation. Groq and a local summary are the backups. Both OpenRouter Decision endpoints returned typed answers on the same specialty mismatch in the browser. The provider report records the actual endpoint, model and latency.

| Offline policy on 675 holdout rows | Fraud labels referred | Legitimate claims referred | Total referrals |
| --- | ---: | ---: | ---: |
| Agent K manual or SIU route | 40 | 78 | 118 |
| Local Decision rules | 40 | 145 | 185 |
| Combined handoff | 40 | 179 | 219 |

Eighty-four referrals were shared, 34 came from Agent K alone, and 101 came from Decision alone. The handoff's 219 referrals included 183 manual and 36 SIU recommendations. The same saved thresholds caught the same 40 fraud labels across all three policies. On this dataset, keeping both referrals increased the review workload. The IEEE paper now reports that difference and separates the fused score cutoff from the operational review route.

The local replay ran at 95 ms median and 149 ms p95 on the test workstation. Cloud timing is recorded separately because it varies by provider and request. Independently labelled company claims and a review-capacity study are still needed to assess a company pilot.

The submission archive excludes live account and claim databases. On a fresh extract, the evaluator and project files work with a new ledger. To populate the optional 20-case portfolio and the 100 benchmark bill records, run `python Approch-1/scripts/seed_database.py` before launching the portal.

## Scope of the local demo

The review routes support a human reviewer. The held-out metrics come from the repository workbook, and the cloud checks use synthetic cases. A company rollout still needs independently labelled claims, review thresholds agreed with investigators, tenant isolation and a tested backup and recovery process.
