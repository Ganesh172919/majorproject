---
title: "ADR-0000: Use Markdown Architectural Decision Records (MADR 4.0.0)"
description: Record key technical and architectural decisions in standardized version-controlled Markdown records.
quadrant: record
owner: "@ramesh-athe"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["Prof. Ramesh Athe", "J. Ganesh", "M. Jagadeshwar", "B. Varshith"]
consulted: ["Systems Architect"]
informed: ["Project Examiners"]
---

# 0000. Use Markdown Architectural Decision Records (MADR 4.0.0)

## Context and Problem Statement

As a multi-student engineering project spanning Classical ML, Tabular Deep Learning, Agentic AI, and Full-Stack Web deployment, key architectural decisions need to be captured systematically so that examiners, new developers, and AI agents can understand the rationale behind design choices.

## Decision Drivers

* Need for lightweight, version-controlled records co-located with source code.
* Need to preserve historical reasoning without relying on memory or undocumented chats.
* Compliance with standard open-source engineering documentation practices.

## Considered Options

* Markdown Architectural Decision Records (MADR 4.0.0)
* Michael Nygard ADR Template
* Unstructured Wiki / Confluence pages

## Decision Outcome

Chosen option: "Markdown Architectural Decision Records (MADR 4.0.0)", because it provides clean YAML front matter, clear pros/cons sections, and renders natively on GitHub.

### Consequences

* Good, because all decisions are tracked under `docs/records/decisions/` and versioned with code.
* Good, because decisions are readily readable by AI coding agents.
* Bad, because contributors must remember to author an ADR when introducing architectural changes.

## More Information

* [MADR Project](https://adr.github.io/madr/)
* Evidence: `docs/records/decisions/`
