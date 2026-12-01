"""Execute every ordinary Python cell in all seven notebooks in source order.

This verifies notebook code under the submission Python runtime without requiring
a Jupyter installation. It is not a browser/kernel rendering or widget test.
Teaching notebooks deliberately retrain their own estimators in memory; they do
not overwrite the canonical fitted checkpoints used by the website.
"""
from __future__ import annotations
import contextlib
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import platform
import sys
import time
import traceback

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "2"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

APPROACH_ROOT = Path(__file__).resolve().parents[1]


def verify_notebooks() -> dict:
    started = time.perf_counter()
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "python": platform.python_version(),
              "method": "Sequential plain Python cell execution; Agg figures; no Jupyter kernel/browser rendering", "notebooks": []}
    captured = io.StringIO()
    for path in sorted((APPROACH_ROOT / "notebooks").glob("0[1-7]_*.ipynb")):
        notebook = json.loads(path.read_text(encoding="utf-8"))
        namespace = {"__name__": "__notebook__"}
        cells = 0
        current = time.perf_counter()
        error = None
        try:
            with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
                print(f"\n=== {path.name} ===")
                for index, cell in enumerate(notebook["cells"]):
                    if cell["cell_type"] != "code":
                        continue
                    source = "".join(cell["source"])
                    exec(compile(source, f"{path.name}:cell-{index + 1}", "exec"), namespace)
                    cells += 1
                    plt.close("all")
        except Exception:
            error = traceback.format_exc()
            captured.write(error)
        row = {"path": path.name, "code_cells_passed": cells, "seconds": time.perf_counter() - current,
               "status": "failed" if error else "passed", "error": error}
        report["notebooks"].append(row)
        print(f"{row['status'].upper()} {path.name}: {cells} code cells", flush=True)
    report["seconds"] = time.perf_counter() - started
    report["passed"] = sum(row["status"] == "passed" for row in report["notebooks"])
    target = APPROACH_ROOT / "evaluation" / "notebook_execution.json"
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    (APPROACH_ROOT / "logs" / "notebook_execution.log").write_text(captured.getvalue(), encoding="utf-8")
    if report["passed"] != 7:
        raise AssertionError(f"Notebook execution failed; see {target}")
    return report


if __name__ == "__main__":
    verify_notebooks()
