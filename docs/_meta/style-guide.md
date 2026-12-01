# Documentation Style Guide & Engineering Standards

**Project:** Health Insurance Fraud Intelligence Platform  
**Authority Order:** Project standards -> This style guide -> Google Developer Documentation Style Guide -> Merriam-Webster

---

## 1. Core Principles

- **Voice and Tone:** Second person ("you"), active voice, present tense. Write for engineers, clinical adjusters, and academic reviewers.
- **Evidence-Based Documentation (Rule R2):** Every non-trivial factual claim (command, default value, port, model architecture, loss function, threshold) must cite source code, configuration files, or executed test logs in an **Evidence** footer.
- **Timelessness (Rule R6):** Avoid transient phrases ("currently", "recently", "in the upcoming release", "new"). State version applicability using front matter `applies_to: ">=1.0.0"`.
- **Absolute Preservation (Rule R1):** Never delete or overwrite baseline documentation. Add new files or append non-destructive sections.
- **Diátaxis Separation (Rule R4):** Maintain clear separation between tutorials (learning-oriented), how-to guides (task-oriented), reference (information-oriented), and explanation (understanding-oriented).
- **Executable Examples (Rule R5):** Every command block must be copy-paste executable. No mock paths that do not exist. Never include `$` or `>` in copy-paste blocks.
- **Security & Privacy (Rule R7):** Never commit real API keys, tokens, or credentials. Use placeholders such as `sk-or-v1-REDACTED` or `.env.example` keys.

---

## 2. Mandatory Front Matter Schema (Rule R10)

All new documentation files in `docs/` must begin with standard YAML front matter:

```yaml
---
title: Short, specific title
description: One sentence saying what the reader gets from this page
quadrant: tutorial | how-to | reference | explanation | record | runbook | policy
audience: [developer, operator, api-consumer, security, auditor, contributor]
owner: "@student-lead-or-adviser"
status: draft | reviewed | stable | deprecated
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [path/to/code/file]
---
```

---

## 3. Formatting Standards

- **Headings:** Sentence case. Single H1 per page. Unique heading titles within the page.
- **Alerts:** Use standard GitHub admonitions (`> [!NOTE]`, `> [!WARNING]`, `> [!IMPORTANT]`, `> [!TIP]`, `> [!CAUTION]`).
- **Diagrams:** Use text-based Mermaid code blocks (`mermaid`) for flowcharts, sequence diagrams, and state diagrams.
- **Tables:** Use Markdown tables with alignment. Keep headers concise and self-describing.
- **Code Blocks:** Always specify language tags (`bash`, `powershell`, `python`, `typescript`, `json`, `yaml`, `text`).
