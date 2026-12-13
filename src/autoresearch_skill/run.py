"""Run state stored in .ars/run.json inside the run worktree."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

ARS_DIR = ".ars"
RUN_FILE = "run.json"


@dataclass
class Run:
    run_id: str
    metric_cmd: str
    parse: dict[str, str]
    direction: str
    scope: list[str]
    guard_cmd: str | None
    repeats: int
    min_delta: str
    budget: int
    best_commit: str
    best_value: float
    iter: int
    timeout: float
    plateau: int
    repo_root: str
    base_commit: str
    branch: str
    worktree: str

    def save(self) -> None:
        directory = Path(self.worktree) / ARS_DIR
        directory.mkdir(parents=True, exist_ok=True)
        (directory / ".gitignore").write_text("*\n", encoding="utf-8")
        tmp = directory / (RUN_FILE + ".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, directory / RUN_FILE)

    @classmethod
    def load(cls, worktree: Path) -> Run:
        data: dict[str, Any] = json.loads((worktree / ARS_DIR / RUN_FILE).read_text("utf-8"))
        names = {f.name for f in fields(cls)}
        data = {k: v for k, v in data.items() if k in names}
        data["worktree"] = str(worktree)
        return cls(**data)


def find_worktree(start: Path) -> Path | None:
    """Return the nearest directory at or above start that holds .ars/run.json."""
    current = start.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ARS_DIR / RUN_FILE).is_file():
            return candidate
    return None
