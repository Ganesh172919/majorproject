"""Check Git-visible files and ignored local sensitive paths; redact all values."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess

from submission_policy import PRIVATE_DIRS, private_reason, secret_findings

ROOT = Path(__file__).resolve().parents[2]


def main():
    visible = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    names = sorted(set(n.decode("utf-8") for n in visible.split(b"\0") if n))
    findings = []
    scanned = 0
    for name in names:
        path = ROOT / name
        if not path.is_file():
            continue
        reason = private_reason(name)
        if reason:
            findings.append(dict(path=name, reason="Git-visible private file: " + reason))
        findings.extend(secret_findings(name, path.read_bytes()))
        scanned += 1
    private = []
    # Inspect local files without descending into dependency trees or Git internals.
    for directory, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", ".venv", "venv", ".submission-venv", "__pycache__", ".build"}]
        for name in files:
            rel = (Path(directory) / name).relative_to(ROOT).as_posix()
            if private_reason(rel):
                private.append(rel)
    payload = b"\0".join(s.encode("utf-8") for s in private) + b"\0"
    ignored = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"], cwd=ROOT,
                             input=payload, capture_output=True, check=False)
    if ignored.returncode not in (0, 1):
        raise RuntimeError("git check-ignore failed")
    ignored_names = {n.decode("utf-8") for n in ignored.stdout.split(b"\0") if n}
    for name in sorted(set(private) - ignored_names):
        findings.append(dict(path=name, reason="Private file lacks a Git ignore rule"))
    report = dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),
                  status="passed" if not findings else "failed", git_visible_files_scanned=scanned,
                  private_local_files_checked=len(private), ignored_private_files=len(ignored_names),
                  findings=findings, values_redacted=True,
                  scope="Recognized provider-key formats, private-key headers, credential/session filenames, "
                        "local databases and identified claims datasets; compressed documents and PDF text scanned. "
                        "This is a bounded release check, not proof that arbitrary secrets or PII cannot exist.")
    (ROOT / "submission/results/security_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if findings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
