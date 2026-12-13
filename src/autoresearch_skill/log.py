"""results.tsv: one row per iteration."""

from __future__ import annotations

import csv
from pathlib import Path

from .run import ARS_DIR

RESULTS_FILE = "results.tsv"
COLUMNS = [
    "iter",
    "commit",
    "status",
    "metric_median",
    "metric_runs",
    "best",
    "delta",
    "seconds",
    "message",
]


def results_path(worktree: Path) -> Path:
    return worktree / ARS_DIR / RESULTS_FILE


def _clean(value: object) -> str:
    return " ".join(str(value).split())


def append(worktree: Path, row: dict[str, object]) -> None:
    path = results_path(worktree)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as fh:
        if new:
            fh.write("\t".join(COLUMNS) + "\n")
        fh.write("\t".join(_clean(row.get(c, "")) for c in COLUMNS) + "\n")


def read(worktree: Path) -> list[dict[str, str]]:
    path = results_path(worktree)
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def plateau(rows: list[dict[str, str]], k: int) -> bool:
    """True when the last k steps (baseline excluded) kept nothing."""
    steps = [r for r in rows if r.get("iter") != "0"]
    if k < 1 or len(steps) < k:
        return False
    return all(r.get("status") != "keep" for r in steps[-k:])
