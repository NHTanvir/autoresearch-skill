from __future__ import annotations

from pathlib import Path

from autoresearch_skill import log
from conftest import PY, git


def test_init_creates_worktree_on_new_branch(repo, started):
    before = git(repo, "status", "--porcelain")
    wt = started()
    assert wt.is_dir()
    assert git(wt, "rev-parse", "--abbrev-ref", "HEAD").strip() == "ars/t1"
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
    assert git(repo, "status", "--porcelain") == before
    assert (wt / ".ars" / "run.json").is_file()
    assert git(wt, "status", "--porcelain") == ""


def test_init_refuses_dirty_or_non_git_repo(repo, ars, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    code, out = ars(plain, "init", "--metric", "echo 1", "--direction", "min")
    assert code == 2
    assert "not a git repository" in out

    (repo / "README.md").write_text("changed\n")
    code, out = ars(repo, "init", "--metric", "echo 1", "--direction", "min")
    assert code == 2
    assert "uncommitted changes" in out


def test_baseline_logged_as_iteration_0(started):
    wt = started()
    rows = log.read(wt)
    assert len(rows) == 1
    assert rows[0]["iter"] == "0"
    assert rows[0]["status"] == "baseline"
    assert float(rows[0]["metric_median"]) == 10.0


def test_baseline_guard_failure_removes_worktree(repo, ars):
    code, out = ars(
        repo,
        "init",
        "--metric",
        f"{PY} metric.py",
        "--direction",
        "min",
        "--run-id",
        "bad",
        "--guard",
        f'{PY} -c "raise SystemExit(1)"',
    )
    assert code == 2
    assert "baseline failed" in out
    assert not Path(repo.parent / "proj-ars-bad").exists()
    assert "ars/bad" not in git(repo, "branch")


def test_metric_json_and_regex_parsing(repo, ars):
    code, out = ars(
        repo,
        "init",
        "--metric",
        f"{PY} -c \"print('score=7.5 ok')\"",
        "--direction",
        "max",
        "--metric-regex",
        r"score=([\d.]+)",
        "--run-id",
        "rx",
    )
    assert code == 0, out
    assert "baseline 7.5" in out
