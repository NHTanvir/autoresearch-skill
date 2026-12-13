"""Run metric and guard commands, parse numbers, and compare against the best."""

from __future__ import annotations

import json
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


class MetricError(Exception):
    pass


@dataclass
class CmdResult:
    returncode: int | None
    stdout: str
    stderr: str
    timed_out: bool
    seconds: float

    @property
    def ok(self) -> bool:
        return not self.timed_out and self.returncode == 0


def _kill_tree(proc: subprocess.Popen[str]) -> None:
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False
        )
    else:
        import os
        import signal

        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_cmd(cmd: str, cwd: Path, timeout: float) -> CmdResult:
    """Run a shell command; on timeout kill its whole process tree."""
    start = time.monotonic()
    if sys.platform == "win32":
        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
    else:
        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            start_new_session=True,
        )
    try:
        out, err = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        out, err = proc.communicate()
        timed_out = True
    return CmdResult(proc.returncode, out, err, timed_out, time.monotonic() - start)


def _json_lookup(data: object, path: str) -> object:
    current = data
    for key in path.split("."):
        if isinstance(current, list):
            current = current[int(key)]
        elif isinstance(current, dict):
            current = current[key]
        else:
            raise KeyError(key)
    return current


def parse_value(stdout: str, parse: dict[str, str], cwd: Path) -> float:
    kind = parse.get("kind", "last-number")
    if kind == "regex":
        match = re.search(parse["pattern"], stdout, re.MULTILINE)
        if not match:
            raise MetricError(f"metric regex {parse['pattern']!r} found no match")
        text = match.group(1) if match.groups() else match.group(0)
        try:
            return float(text)
        except ValueError as exc:
            raise MetricError(f"metric regex matched {text!r}, not a number") from exc
    if kind == "json":
        source = parse.get("file")
        try:
            raw = (cwd / source).read_text("utf-8") if source else stdout
            value = _json_lookup(json.loads(raw), parse["path"])
            if isinstance(value, bool) or not isinstance(value, (int, float, str)):
                raise ValueError(value)
            return float(value)
        except (OSError, ValueError, KeyError, IndexError) as exc:
            raise MetricError(f"could not read JSON path {parse['path']!r}: {exc}") from exc
    numbers = NUMBER.findall(stdout)
    if not numbers:
        raise MetricError("metric command printed no number")
    return float(numbers[-1])


def measure(
    cmd: str, parse: dict[str, str], cwd: Path, timeout: float, repeats: int
) -> list[float]:
    """Run the metric command repeats times; raise MetricError on any crash."""
    values = []
    for _ in range(repeats):
        result = run_cmd(cmd, cwd, timeout)
        if result.timed_out:
            raise MetricError(f"metric timed out after {timeout:g}s")
        if result.returncode != 0:
            tail = (result.stderr.strip() or result.stdout.strip()).splitlines()[-1:]
            detail = f": {tail[0]}" if tail else ""
            raise MetricError(f"metric exited {result.returncode}{detail}")
        values.append(parse_value(result.stdout, parse, cwd))
    return values


def median(values: list[float]) -> float:
    return float(statistics.median(values))


def improvement(direction: str, best: float, value: float) -> float:
    """Positive when value is better than best."""
    return best - value if direction == "min" else value - best


def parse_min_delta(text: str) -> tuple[float, bool]:
    text = text.strip()
    percent = text.endswith("%")
    number = float(text[:-1] if percent else text)
    if number < 0:
        raise ValueError("min-delta must not be negative")
    return number, percent


def threshold(min_delta: str, best: float) -> float:
    number, percent = parse_min_delta(min_delta)
    return abs(best) * number / 100 if percent else number
