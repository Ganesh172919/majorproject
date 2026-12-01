---
title: "ADR-0004: Tabular Deep Learning Architectures with PyTorch"
description: Benchmark five diverse PyTorch tabular deep learning architectures against classical gradient-boosted trees.
quadrant: record
owner: "@jagadeshwar"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["M. Jagadeshwar"]
consulted: ["Prof. Ramesh Athe"]
informed: ["Project Examiners"]
---

# 0004. Tabular Deep Learning Architectures with PyTorch

## Context and Problem Statement

While tree-based models (XGBoost, Random Forest) excel on tabular data, clinical insurance fraud often involves complex non-linear feature interactions and high-dimensional categorical relationships. Evaluating modern tabular deep learning architectures provides a critical benchmark for research and examination defense.

## Decision Drivers

* Exploration of multi-head self-attention on tabular embeddings.
* Direct comparison of 5 neural architectures against classical ML champions.
* Transparent documentation of both successes and failures (e.g. TabTransformer vs Autoencoder).

## Considered Options

* Standard Dense MLP only.
* Five diverse neural architectures: MLP, ResidualMLP, CNN1D, TabTransformer, and Autoencoder.

## Decision Outcome

Chosen option: "Five diverse neural architectures", implemented in PyTorch 2.0+ under `Approch-2-DL/scripts/`.

### Consequences

* Good, because `TabTransformer` proved to be the Deep Learning champion ($F_1 = 0.9091$, PR-AUC $= 0.9712$), effectively learning multi-feature attention weights.
* Good, because `CNN1D` demonstrated strong feature-locality aggregation ($F_1 = 0.9091$).
* Good, because the failure of the unsupervised `Autoencoder` ($F_1 = 0.0299$) provided valuable insights into why unsupervised methods struggle with subtle healthcare fraud.
* Bad, because deep learning inference has higher latency (~8.5 ms vs 1.2 ms for XGBoost).

## More Information

* Evidence: `Approch-2-DL/scripts/dl_advanced_models.py`, `Approch-2-DL/models/`
