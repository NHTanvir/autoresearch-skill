# Changelog

All notable changes to this project are listed here.

## [Unreleased]

## [0.1.0]

### Added

- `ars init`: creates a git worktree on a new `ars/<run-id>` branch, measures the baseline as iteration 0 and refuses a dirty tree or a folder that is not a git repository.
- `ars step`: checks the change against `--scope`, commits it, runs the metric `--repeats` times, takes the median, keeps it only if it beats the best by `--min-delta` and the `--guard` command passes, and otherwise resets to the best commit.
- Statuses `keep`, `discard`, `scope`, `guard` and `crash`, logged to `.ars/results.tsv`.
- Metric parsing: last number in the output, `--metric-regex`, or `--metric-json` from stdout or `--metric-file`.
- Per-command `--timeout` that kills the whole process tree.
- `ars status` with a plateau flag, and `ars finish` with a Markdown summary and optional `--cleanup`.
- Exit codes: 0 step evaluated, 1 internal error, 2 usage or repo error, 3 budget spent.
- `skills/autoresearch/SKILL.md` and the generated `dist/AGENTS.block.md` for agents without skill support.
