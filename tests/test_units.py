from __future__ import annotations

import pytest

from autoresearch_skill import log, metric, scope


@pytest.mark.parametrize(
    ("path", "pattern", "expected"),
    [
        ("src/a.py", "src/**", True),
        ("src/a/b.py", "src/**", True),
        ("src/a/b.py", "src/*.py", False),
        ("src/a.py", "src/*.py", True),
        ("lib/a.py", "src/**", False),
        ("src\\win\\a.py", "src/**", True),
        ("a/b/test_x.py", "**/test_*.py", True),
        ("test_x.py", "**/test_*.py", True),
    ],
)
def test_scope_matches(path, pattern, expected):
    assert scope.matches(path, pattern) is expected


def test_scope_empty_allows_everything():
    assert scope.outside(["anything"], []) == []


def test_threshold_absolute_and_percent():
    assert metric.threshold("0.5", 100) == 0.5
    assert metric.threshold("2%", 50) == 1.0
    with pytest.raises(ValueError):
        metric.parse_min_delta("-1")


def test_improvement_direction():
    assert metric.improvement("min", 10, 8) == 2
    assert metric.improvement("max", 10, 8) == -2


def test_parse_json_path(tmp_path):
    (tmp_path / "out.json").write_text('{"results": {"scores": [0.1, 0.9]}}')
    spec = {"kind": "json", "path": "results.scores.1", "file": "out.json"}
    assert metric.parse_value("", spec, tmp_path) == 0.9
    with pytest.raises(metric.MetricError):
        metric.parse_value("", {"kind": "json", "path": "missing"}, tmp_path)


def test_plateau_needs_k_steps():
    rows = [{"iter": "0", "status": "baseline"}, {"iter": "1", "status": "discard"}]
    assert not log.plateau(rows, 2)
    rows.append({"iter": "2", "status": "crash"})
    assert log.plateau(rows, 2)
    rows.append({"iter": "3", "status": "keep"})
    assert not log.plateau(rows, 2)
