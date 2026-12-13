"""ars: init | step | status | finish."""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

from . import __version__, gitops, log, metric, scope
from .run import Run, find_worktree

EXIT_OK = 0
EXIT_INTERNAL = 1
EXIT_USAGE = 2
EXIT_BUDGET = 3


class UsageError(Exception):
    pass


def _fmt(value: float) -> str:
    return f"{value:.6g}"


def _parse_spec(args: argparse.Namespace) -> dict[str, str]:
    if args.metric_regex and args.metric_json:
        raise UsageError("use either --metric-regex or --metric-json, not both")
    if args.metric_regex:
        return {"kind": "regex", "pattern": args.metric_regex}
    if args.metric_json:
        spec = {"kind": "json", "path": args.metric_json}
        if args.metric_file:
            spec["file"] = args.metric_file
        return spec
    if args.metric_file:
        raise UsageError("--metric-file needs --metric-json")
    return {"kind": "last-number"}


def _split_scope(values: list[str] | None) -> list[str]:
    result: list[str] = []
    for value in values or []:
        result.extend(p.strip() for p in value.split(",") if p.strip())
    return result


def _load_run(cwd: Path) -> Run:
    worktree = find_worktree(cwd)
    if worktree is None:
        raise UsageError("no ars run found here; run `ars init` or cd into the run worktree")
    return Run.load(worktree)


def cmd_init(args: argparse.Namespace, cwd: Path) -> int:
    try:
        root = gitops.repo_root(cwd)
    except (gitops.GitError, FileNotFoundError) as exc:
        raise UsageError(f"not a git repository: {exc}") from exc
    try:
        base = gitops.head(root)
    except gitops.GitError as exc:
        raise UsageError("the repository has no commits yet; make a first commit") from exc
    if gitops.is_dirty(root):
        raise UsageError("working tree has uncommitted changes; commit or stash them first")
    if args.repeats < 1 or args.budget < 1:
        raise UsageError("--repeats and --budget must be at least 1")
    try:
        metric.parse_min_delta(args.min_delta)
    except ValueError as exc:
        raise UsageError(
            f"bad --min-delta {args.min_delta!r}: use a number or a percentage like 1%"
        ) from exc
    parse = _parse_spec(args)

    run_id = args.run_id or time.strftime("%Y%m%d-%H%M%S")
    branch = f"ars/{run_id}"
    if gitops.branch_exists(root, branch):
        raise UsageError(f"branch {branch} already exists; pick another --run-id")
    worktree = (
        Path(args.worktree).resolve()
        if args.worktree
        else root.parent / f"{root.name}-ars-{run_id}"
    )
    if worktree.exists():
        raise UsageError(f"{worktree} already exists; pass --worktree to choose another path")

    gitops.add_worktree(root, worktree, branch, base)
    run = Run(
        run_id=run_id,
        metric_cmd=args.metric,
        parse=parse,
        direction=args.direction,
        scope=_split_scope(args.scope),
        guard_cmd=args.guard,
        repeats=args.repeats,
        min_delta=args.min_delta,
        budget=args.budget,
        best_commit=base,
        best_value=0.0,
        iter=0,
        timeout=args.timeout,
        plateau=args.plateau,
        repo_root=str(root),
        base_commit=base,
        branch=branch,
        worktree=str(worktree),
    )
    run.save()

    start = time.monotonic()
    try:
        runs = metric.measure(run.metric_cmd, parse, worktree, run.timeout, run.repeats)
        if run.guard_cmd and not metric.run_cmd(run.guard_cmd, worktree, run.timeout).ok:
            raise metric.MetricError("guard command fails on the baseline")
    except metric.MetricError as exc:
        gitops.remove_worktree(root, worktree)
        gitops.delete_branch(root, branch)
        raise UsageError(f"baseline failed: {exc}") from exc

    run.best_value = metric.median(runs)
    run.save()
    log.append(
        worktree,
        {
            "iter": 0,
            "commit": base[:12],
            "status": "baseline",
            "metric_median": _fmt(run.best_value),
            "metric_runs": ",".join(_fmt(v) for v in runs),
            "best": _fmt(run.best_value),
            "delta": "",
            "seconds": f"{time.monotonic() - start:.2f}",
            "message": "baseline",
        },
    )
    print(f"baseline {_fmt(run.best_value)} ({run.direction}) on branch {branch}")
    print(f"worktree: {worktree}")
    print('next: edit files in the worktree, then run `ars step -m "what I tried"` there')
    return EXIT_OK


def cmd_step(args: argparse.Namespace, cwd: Path) -> int:
    run = _load_run(cwd)
    wt = Path(run.worktree)
    if run.iter >= run.budget:
        print(f"budget spent ({run.iter}/{run.budget}); run `ars finish`")
        return EXIT_BUDGET
    if gitops.head(wt) != run.best_commit:
        gitops.soft_reset(wt, run.best_commit)
    changed = gitops.changed_files(wt)
    if not changed:
        raise UsageError("no changes to evaluate; edit a file first")

    run.iter += 1
    start = time.monotonic()
    message = args.message or "(no message)"
    row: dict[str, object] = {"iter": run.iter, "message": message}
    best_before = run.best_value
    out_of_scope = scope.outside(changed, run.scope)

    if out_of_scope:
        gitops.reset_to(wt, run.best_commit)
        status = "scope"
        detail = "outside scope: " + ", ".join(out_of_scope[:5])
        row["commit"] = ""
    else:
        commit = gitops.commit_all(wt, f"ars {run.iter}: {message}")
        row["commit"] = commit[:12]
        try:
            runs = metric.measure(run.metric_cmd, run.parse, wt, run.timeout, run.repeats)
        except metric.MetricError as exc:
            gitops.reset_to(wt, run.best_commit)
            status, detail = "crash", str(exc)
        else:
            value = metric.median(runs)
            gain = metric.improvement(run.direction, best_before, value)
            needed = metric.threshold(run.min_delta, best_before)
            row["metric_median"] = _fmt(value)
            row["metric_runs"] = ",".join(_fmt(v) for v in runs)
            row["delta"] = _fmt(gain)
            if gain > 0 and gain >= needed:
                guard = metric.run_cmd(run.guard_cmd, wt, run.timeout) if run.guard_cmd else None
                if guard is not None and not guard.ok:
                    gitops.reset_to(wt, run.best_commit)
                    status, detail = "guard", f"{_fmt(value)} but guard failed"
                else:
                    run.best_commit, run.best_value = commit, value
                    status, detail = "keep", f"{_fmt(best_before)} -> {_fmt(value)}"
            else:
                gitops.reset_to(wt, run.best_commit)
                status = "discard"
                detail = f"{_fmt(value)} vs best {_fmt(best_before)} (needed gain {_fmt(needed)})"

    row["status"] = status
    row["best"] = _fmt(run.best_value)
    row["seconds"] = f"{time.monotonic() - start:.2f}"
    log.append(wt, row)
    run.save()
    print(f"iter {run.iter}/{run.budget} {status}: {detail}")
    if run.iter >= run.budget:
        print("budget spent; run `ars finish`")
    elif log.plateau(log.read(wt), run.plateau):
        print(f"plateau: no keep in the last {run.plateau} steps; try a different idea")
    return EXIT_OK


def cmd_status(args: argparse.Namespace, cwd: Path) -> int:
    run = _load_run(cwd)
    rows = log.read(Path(run.worktree))
    cols = ["iter", "status", "metric_median", "best", "delta", "message"]
    table = [cols] + [[r.get(c, "") for c in cols] for r in rows]
    widths = [max(len(line[i]) for line in table) for i in range(len(cols) - 1)]
    for line in table:
        print("  ".join(v.ljust(w) for v, w in zip(line, widths, strict=False)) + "  " + line[-1])
    flag = "yes" if log.plateau(rows, run.plateau) else "no"
    print(
        f"\nrun {run.run_id}: best {_fmt(run.best_value)} ({run.direction}), "
        f"iterations {run.iter}/{run.budget}, plateau: {flag}"
    )
    return EXIT_OK


def cmd_finish(args: argparse.Namespace, cwd: Path) -> int:
    run = _load_run(cwd)
    wt = Path(run.worktree)
    rows = log.read(wt)
    baseline = float(rows[0]["metric_median"]) if rows else run.best_value
    gain = metric.improvement(run.direction, baseline, run.best_value)
    pct = f" ({gain / abs(baseline) * 100:+.2f}%)" if baseline else ""
    counts = Counter(r["status"] for r in rows if r.get("iter") != "0")
    statuses = ("keep", "discard", "scope", "guard", "crash")
    tally = ", ".join(f"{s} {counts.get(s, 0)}" for s in statuses)
    kept = gitops.commits_between(wt, run.base_commit, run.best_commit)

    lines = [
        f"# ars run {run.run_id}",
        "",
        f"- Metric: `{run.metric_cmd}` ({run.direction})",
        f"- Baseline: {_fmt(baseline)} -> best: {_fmt(run.best_value)}, gain {_fmt(gain)}{pct}",
        f"- Iterations: {run.iter}/{run.budget} ({tally})",
        f"- Branch: `{run.branch}`",
        "",
        "## Kept commits",
        "",
    ]
    lines += [f"- {sha} {subject}" for sha, subject in kept] or ["- none"]
    lines += [
        "",
        "## Next",
        "",
        f"Review with `git log -p {run.base_commit[:12]}..{run.branch}`, then from your repo run",
        f"`git merge {run.branch}` or `git cherry-pick {run.base_commit[:12]}..{run.branch}`.",
    ]
    print("\n".join(lines))
    if args.cleanup:
        gitops.remove_worktree(Path(run.repo_root), wt)
        print(f"\nworktree removed; branch {run.branch} kept")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ars",
        description="Keep-or-discard experiment loop: the agent edits, ars measures.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-C", dest="directory", help="run as if started in this directory")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create the run worktree and measure the baseline")
    p.add_argument("--metric", required=True, help="shell command that prints the metric")
    p.add_argument("--direction", required=True, choices=["min", "max"])
    p.add_argument("--scope", action="append", help="glob(s) the agent may change, e.g. 'src/**'")
    p.add_argument("--guard", help="shell command that must exit 0 for a keep, e.g. 'pytest -q'")
    p.add_argument("--repeats", type=int, default=1, help="metric runs per step; median is used")
    p.add_argument("--min-delta", default="0", help="minimum gain to keep: number or percent")
    p.add_argument("--budget", type=int, default=20, help="maximum number of steps")
    p.add_argument("--timeout", type=float, default=600.0, help="seconds per command run")
    p.add_argument("--metric-regex", help="regex whose first group is the metric")
    p.add_argument("--metric-json", help="dotted JSON path to the metric, e.g. results.score")
    p.add_argument("--metric-file", help="read JSON from this file instead of stdout")
    p.add_argument("--plateau", type=int, default=5, help="steps without a keep before a plateau")
    p.add_argument("--run-id", help="run name; default is a timestamp")
    p.add_argument("--worktree", help="worktree path; default is ../<repo>-ars-<run-id>")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("step", help="measure the current edit and keep or reset it")
    p.add_argument("-m", "--message", help="one line on what this edit tries")
    p.set_defaults(func=cmd_step)

    p = sub.add_parser("status", help="show results and the plateau flag")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("finish", help="print a Markdown summary of the run")
    p.add_argument("--cleanup", action="store_true", help="remove the worktree; keep the branch")
    p.set_defaults(func=cmd_finish)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else EXIT_USAGE
    cwd = Path(args.directory).resolve() if args.directory else Path.cwd()
    try:
        result: int = args.func(args, cwd)
        return result
    except UsageError as exc:
        print(f"ars: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except gitops.GitError as exc:
        print(f"ars: git: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except Exception as exc:
        print(f"ars: internal error: {exc!r}", file=sys.stderr)
        return EXIT_INTERNAL


if __name__ == "__main__":
    sys.exit(main())
