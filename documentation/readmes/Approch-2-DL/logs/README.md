# Approach 2 Neural Training Histories & Logs (`Approch-2-DL/logs/`)

## 1. Directory Overview

This directory stores serialized training histories, learning rate adjustments, and epoch-level metric logs recorded during PyTorch model optimization.

---

## 2. File Inventory

- `mlp_training_summary.json`: Epoch summary recording best validation epoch (Epoch 34), final test metrics, and training elapsed time ($\approx 4.43\text{ seconds}$).
- `training_history.json`: Complete numerical array of epoch-by-epoch training loss, validation loss, validation PR-AUC, and learning rate progression across all 49 completed epochs.
- `submission_training.log` (`4,906` bytes): Multi-regime deep-learning training log produced by the `submission/` benchmark runs.

> [!NOTE]
> **Latest Recorded Run (`mlp_training_summary.json`):** `epochs_requested: 100`, `epochs_completed: 49`, `best_epoch: 34`, `best_val_pr_auc: 0.9782`, and `training_seconds: 7.71` on CPU (`seed: 42`, `batch_size: 128`, `learning_rate: 0.001`).
