# Template E: Dataset or Corpus Datasheet

```markdown
---
title: "Datasheet: <corpus name>"
description: "Provenance, composition and handling of <corpus>"
quadrant: record
audience: [auditor, developer]
owner: "@<team>"
status: reviewed
last_reviewed: YYYY-MM-DD
review_every_days: 180
---

# Datasheet: <corpus name>

## Motivation
<Why it exists, who funded or owns it, which systems use it.>

## Composition
<What the records are, counts (only measured numbers), languages, formats, labels, splits, versions.>

## Collection and provenance
<Sources, collection method, time range, licenses and terms, consent where relevant.>

## Preprocessing
<Cleaning, deduplication, filtering, chunking and embedding parameters, scripts (paths).>

## Sensitive content and privacy
<PII present or removed, redaction method, special categories, known biases, legal basis where applicable.>

## Uses
<Intended uses, uses to avoid.>

## Distribution and access
<Where it is stored, who can access, encryption.>

## Maintenance
<Owner, refresh cadence, versioning, retention, deletion procedure, how to report a problem.>

**Evidence:** <ingestion code paths, config>
```
