"""Create and verify an online SQLite backup of the configured claim ledger."""

from argparse import ArgumentParser
from contextlib import closing
from datetime import datetime, timezone
from hashlib import file_digest
from pathlib import Path
import json
import sqlite3
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))

from src.config import DATABASE_PATH

LEDGER_TABLES = ("users", "claims", "evaluations", "adjudication_audits", "user_chat_logs")


def snapshot(source: Path, destination: Path) -> None:
    if destination.exists():
        raise FileExistsError(destination)
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True, timeout=10)) as current:
        with closing(sqlite3.connect(destination, timeout=10)) as copy:
            current.backup(copy, pages=256, sleep=0.05)


def verify(path: Path) -> dict[str, int]:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        return {table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in LEDGER_TABLES}


def backup(source: Path, output_dir: Path, restore_drill: bool) -> dict:
    if not source.is_file():
        raise FileNotFoundError(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = output_dir.resolve() / f"claims_decision_{stamp}_{uuid4().hex[:8]}.db"
    with TemporaryDirectory(prefix=".ledger-backup-", dir=output_dir) as work:
        staged = Path(work) / "backup.db"
        snapshot(source, staged)
        counts = verify(staged)
        if restore_drill:
            restored = Path(work) / "restore-drill.db"
            snapshot(staged, restored)
            if verify(restored) != counts:
                raise ValueError("Restore drill table counts differ from the backup")
        staged.replace(target)
    with target.open("rb") as saved:
        sha = file_digest(saved, "sha256").hexdigest()
    return {"backup": str(target), "bytes": target.stat().st_size, "sha256": sha,
            "integrity": "ok", "restore_drill": "passed" if restore_drill else "not requested"}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DATABASE_PATH)
    parser.add_argument("--output-dir", type=Path, default=DATABASE_PATH.parent / "backups")
    parser.add_argument("--restore-drill", action="store_true",
                        help="Restore to a disposable database and verify the five ledger tables")
    args = parser.parse_args()
    print(json.dumps(backup(args.source, args.output_dir, args.restore_drill), indent=2))
