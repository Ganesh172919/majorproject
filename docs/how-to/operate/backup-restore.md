---
title: "How to Backup and Restore SQLite Audit Data"
description: Procedures for safely backing up, verifying, and restoring the SQLite adjudication audit database and user accounts.
quadrant: how-to
audience: [operator, maintainer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-12
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/database/claims_decision.db", "Approch-1/src/database.py", "Approch-1/scripts/backup_ledger.py"]
---

# How to Backup and Restore SQLite Audit Data

Use this guide to back up the claim adjudication database (`Approch-1/database/claims_decision.db`) and recover it after a failure.

---

## 1. Backup Procedure

SQLite databases with active WAL (Write-Ahead Logging) should be backed up using the SQLite `.backup` command or a Python lock-safe snapshot to avoid partial writes.

Run the backup and restore drill from the project root while the portal is running.

```powershell
python Approch-1/scripts/backup_ledger.py --restore-drill
```

The command reports the timestamped file, size and SHA-256 hash. Use `--source` for an alternate ledger or `--output-dir` for a separate volume. Store the file with the same access controls as the ledger because it contains account and claim data.

---

## 2. Integrity Verification

The command checks SQLite integrity before publishing the snapshot. With `--restore-drill`, it restores the snapshot into a temporary database and checks the row counts for users, claims, evaluations, adjudication audits and chat logs. Compare the reported SHA-256 with `Get-FileHash -Algorithm SHA256` after copying a backup to other storage.

## 3. Restore Procedure

If `claims_decision.db` is corrupted:

1. Verify the chosen backup hash and restore it into an isolated copy before replacing the working ledger.
2. Stop the portal on port 8001 and any other process writing to the same database.
3. Move the damaged database and any matching `-wal` or `-shm` files to a recovery directory together. Copy the verified backup to the configured database path.
4. Restart the portal, check health and sign in to verify a known claim and its execution log.
   ```powershell
   curl http://127.0.0.1:8001/api/health
   ```

**Evidence:** `Approch-1/database/claims_decision.db`, `Approch-1/src/database.py`
