from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from autoresearch_skill.cli import main

METRIC = """\
import pathlib, sys, time
text = pathlib.Path("src/value.txt").read_text().strip()
if text == "sleep":
    time.sleep(30)
if text == "boom":
    sys.exit(4)
counter = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
if counter is not None:
    n = int(counter.read_text()) if counter.exists() else 0
    counter.write_text(str(n + 1))
    if n % 3 == 1:
        print("time: 1000.0")
        sys.exit(0)
print("time:", text)
"""


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "commit.gpgsign", "false")
    (root / "metric.py").write_text(METRIC)
    (root / "src" / "value.txt").write_text("10\n")
    (root / "README.md").write_text("demo\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    return root


PY = f'"{sys.executable}"'


@pytest.fixture
def ars(capsys: pytest.CaptureFixture[str]) -> Callable[..., tuple[int, str]]:
    def run(cwd: Path, *args: str) -> tuple[int, str]:
        code = main(["-C", str(cwd), *args])
        captured = capsys.readouterr()
        return code, captured.out + captured.err

    return run


@pytest.fixture
def started(repo: Path, ars: Callable[..., tuple[int, str]]) -> Callable[..., Path]:
    def start(*extra: str) -> Path:
        code, out = ars(
            repo,
            "init",
            "--metric",
            f"{PY} metric.py",
            "--direction",
            "min",
            "--run-id",
            "t1",
            *extra,
        )
        assert code == 0, out
        return repo.parent / "proj-ars-t1"

    return start


def set_value(worktree: Path, value: str) -> None:
    (worktree / "src" / "value.txt").write_text(value + "\n")
