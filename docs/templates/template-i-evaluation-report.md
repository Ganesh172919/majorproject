# Template I: Evaluation Plan and Report (AI)

```markdown
---
title: "Evaluation report: <name> <YYYY-MM-DD>"
description: "Results of evaluating <system version> on <dataset version>"
quadrant: record
audience: [auditor, developer]
owner: "@<team>"
status: reviewed
last_reviewed: YYYY-MM-DD
review_every_days: 365
---

# Evaluation report: <name>

## Subject
System version: <git sha or tag> | Models: <ids> | Prompt versions: <ids> | Index version: <id>

## Dataset
Golden set: <name, version, size, sourcing, how it was labelled>

## Method
* Retrieval metrics: context precision, context recall
* Generation metrics: faithfulness, answer relevancy
* Reproduce with: `<exact command>`

## Results
| Metric | Release threshold | Result | Previous | Change |
|---|---|---|---|---|
```
