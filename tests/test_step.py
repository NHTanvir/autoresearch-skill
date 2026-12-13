from __future__ import annotations

from autoresearch_skill import log
from conftest import PY, git, set_value


def test_step_keeps_real_improvement(started, ars):
    wt = started()
    set_value(wt, "8")
    code, out = ars(wt, "step", "-m", "faster")
    assert code == 0, out
    assert "keep" in out
    rows = log.read(wt)
    assert rows[-1]["status"] == "keep"
    assert rows[-1]["best"] == "8"
    assert "ars 1: faster" in git(wt, "log", "-1", "--format=%s")


def test_step_discards_regression_and_resets_to_best(started, ars):
    wt = started()
    set_value(wt, "8")
    ars(wt, "step", "-m", "good")
    best = git(wt, "rev-parse", "HEAD").strip()
    set_value(wt, "12")
    (wt / "src" / "new.txt").write_text("x")
    code, out = ars(wt, "step", "-m", "worse")
    assert code == 0
    assert "discard" in out
    assert git(wt, "rev-parse", "HEAD").strip() == best
    assert (wt / "src" / "value.txt").read_text().strip() == "8"
    assert not (wt / "src" / "new.txt").exists()
    assert git(wt, "status", "--porcelain") == ""


def test_step_rejects_out_of_scope_change(started, ars, tmp_path):
    wt = started("--scope", "src/**")
    marker = tmp_path / "count"
    (wt / "metric.py").write_text(f"open(r'{marker}', 'w').write('ran')\nprint(1)\n")
    code, out = ars(wt, "step", "-m", "cheat")
    assert code == 0
    assert "scope" in out
    assert not marker.exists()
    assert log.read(wt)[-1]["status"] == "scope"
    assert git(wt, "status", "--porcelain") == ""


def test_guard_failure_discards_even_if_metric_improves(repo, ars):
    check = "import pathlib,sys; sys.exit(pathlib.Path('src/value.txt').read_text().strip() == '1')"
    guard = f'{PY} -c "{check}"'
    code, out = ars(
        repo,
        "init",
        "--metric",
        f"{PY} metric.py",
        "--direction",
        "min",
        "--run-id",
        "g",
        "--guard",
        guard,
    )
    assert code == 0, out
    wt = repo.parent / "proj-ars-g"
    set_value(wt, "1")
    code, out = ars(wt, "step", "-m", "breaks tests")
    assert code == 0
    assert "guard" in out
    assert (wt / "src" / "value.txt").read_text().strip() == "10"


def test_change_within_min_delta_is_discarded(started, ars):
    wt = started("--min-delta", "5%")
    set_value(wt, "9.8")
    code, out = ars(wt, "step", "-m", "tiny")
    assert "discard" in out
    set_value(wt, "9")
    code, out = ars(wt, "step", "-m", "big")
    assert "keep" in out


def test_repeats_use_median(repo, ars, tmp_path):
    counter = tmp_path / "counter"
    code, out = ars(
        repo,
        "init",
        "--metric",
        f'{PY} metric.py "{counter}"',
        "--direction",
        "min",
        "--run-id",
        "r",
        "--repeats",
        "3",
    )
    assert code == 0, out
    wt = repo.parent / "proj-ars-r"
    assert log.read(wt)[0]["metric_median"] == "10"
    set_value(wt, "9")
    code, out = ars(wt, "step", "-m", "noisy but better")
    row = log.read(wt)[-1]
    assert row["status"] == "keep"
    assert row["metric_runs"].split(",").count("1000") == 1
    assert row["metric_median"] == "9"


def test_metric_timeout_logged_as_crash(started, ars):
    wt = started("--timeout", "2")
    set_value(wt, "sleep")
    code, out = ars(wt, "step", "-m", "hangs")
    assert code == 0
    assert "crash" in out
    assert log.read(wt)[-1]["status"] == "crash"
    assert (wt / "src" / "value.txt").read_text().strip() == "10"


def test_nonzero_exit_logged_as_crash(started, ars):
    wt = started()
    set_value(wt, "boom")
    code, out = ars(wt, "step", "-m", "breaks")
    assert code == 0
    assert "crash" in out


def test_budget_spent_exits_3(started, ars):
    wt = started("--budget", "1")
    set_value(wt, "11")
    code, out = ars(wt, "step", "-m", "one")
    assert code == 0
    assert "budget spent" in out
    set_value(wt, "5")
    code, out = ars(wt, "step", "-m", "two")
    assert code == 3


def test_plateau_flag_after_k_discards(started, ars):
    wt = started("--plateau", "2")
    code, out = ars(wt, "status")
    assert "plateau: no" in out
    for value in ("11", "12"):
        set_value(wt, value)
        ars(wt, "step", "-m", f"try {value}")
    code, out = ars(wt, "status")
    assert code == 0
    assert "plateau: yes" in out


def test_step_without_changes_is_usage_error(started, ars):
    wt = started()
    code, out = ars(wt, "step", "-m", "nothing")
    assert code == 2
    assert "no changes" in out


def test_agent_commits_are_folded_into_the_step(started, ars):
    wt = started()
    set_value(wt, "7")
    git(wt, "commit", "-qam", "agent committed by itself")
    code, out = ars(wt, "step", "-m", "self-commit")
    assert "keep" in out
    assert git(wt, "log", "-1", "--format=%s").strip() == "ars 1: self-commit"


def test_finish_summary_and_cleanup(repo, started, ars):
    wt = started()
    set_value(wt, "6")
    ars(wt, "step", "-m", "win")
    code, out = ars(wt, "finish", "--cleanup")
    assert code == 0
    assert "Baseline: 10 -> best: 6" in out
    assert "ars 1: win" in out
    assert "git merge ars/t1" in out
    assert not wt.exists()
    assert "ars/t1" in git(repo, "branch")
