# autoresearch-skill: Karpathy-style autoresearch loop for Claude Code, Codex and any agent

Give your coding agent a metric and a budget; `ars` measures every try, keeps only real wins in an isolated worktree, and logs the lot.

```
uv tool install autoresearch-skill
ars init --metric "python bench.py" --direction min --scope "src/**" --budget 20
# agent loop: one edit in the worktree → ars step -m "what I tried"; end: ars finish
```

The idea comes from [karpathy/autoresearch](https://github.com/karpathy/autoresearch): an agent changes code, a fixed metric decides whether the change stays, and the loop repeats. `autoresearch-skill` is a small, tool-measured version of that loop for any repository and any agent that can run a shell command.

## Why

- **The tool measures, not the model.** `ars step` runs the metric and the guard, compares with the best, commits or resets, and writes the log. The agent never reports its own number.
- **Isolated runs.** `ars init` creates a git worktree on branch `ars/<run-id>`. Your working tree and main branch are not touched. Failed tries are reset inside the run branch, so there are no revert commits.
- **Noise-aware keep.** `--repeats 3` takes the median, and a change is kept only if it beats the best by `--min-delta` (absolute or `%`) and `--guard` passes.
- **Scope checked before measuring.** A change outside the `--scope` globs is reset and logged as `scope`; the metric does not run.
- **One small skill.** One `SKILL.md` of about 600 words describes the whole loop.
- **Any agent, any OS.** A pure standard-library Python CLI with no bash or Node hooks. CI runs on Linux, macOS and Windows.

## Install

Requires Python 3.11 or newer and git.

```
uv tool install autoresearch-skill        # once published to PyPI
uv tool install git+https://github.com/NHTanvir/autoresearch-skill   # from source today
pipx install autoresearch-skill           # alternative
```

This installs two equivalent commands: `ars` and `autoresearch-skill`.

### Add the skill to your agent

- **Claude Code** and other agents that read `SKILL.md`: copy `skills/autoresearch/` into `~/.claude/skills/` (all projects) or `.claude/skills/` (one project).
- **Codex, OpenCode, Cursor and others**: paste [`dist/AGENTS.block.md`](dist/AGENTS.block.md) into your `AGENTS.md` or rules file.

Then ask the agent something like: "Use autoresearch to make `python bench.py` faster. Only touch `src/`, keep `pytest -q` green, 20 tries."

## Usage

```
ars init --metric CMD --direction {min,max} [--scope GLOB] [--guard CMD]
         [--repeats N] [--min-delta X|X%] [--budget N] [--timeout SEC]
         [--metric-regex RE | --metric-json PATH [--metric-file FILE]]
         [--plateau K] [--run-id ID] [--worktree PATH]
ars step -m "what I tried"
ars status
ars finish [--cleanup]
```

All commands accept `-C DIR` to run as if started in `DIR`.

| Command | What it does |
| --- | --- |
| `init` | Refuses a dirty tree or a non-git folder. Creates `../<repo>-ars-<run-id>` on branch `ars/<run-id>`, runs the metric (and guard) as the baseline, logs it as iteration 0. |
| `step` | Takes everything changed in the worktree, checks the scope, commits, runs the metric `--repeats` times, then keeps or resets to the best commit. Prints one verdict line. |
| `status` | Prints `results.tsv` as a table with the best value and a plateau flag (no keep in the last `--plateau` steps). |
| `finish` | Prints a Markdown summary: baseline, best, kept commits and the merge command. `--cleanup` removes the worktree but keeps the branch. |

### Verdicts

| Status | Meaning | What happens |
| --- | --- | --- |
| `keep` | Median beat the best by at least `--min-delta` and the guard passed | Commit becomes the new best |
| `discard` | Not better, or not better by enough | Reset to best |
| `scope` | Changed a file outside `--scope` | Reset to best, metric not run |
| `guard` | Metric improved but the guard command failed | Reset to best |
| `crash` | Metric exited non-zero, printed no number, or timed out | Reset to best |

### Exit codes

`0` step evaluated (any verdict) · `1` internal error · `2` usage or repo error · `3` budget spent.

### Reading the metric

By default `ars` uses the last number the metric command prints. Use `--metric-regex 'time: ([\d.]+)'` to pick the first capture group, or `--metric-json results.score` to read a dotted path from JSON on stdout, or from a file with `--metric-file out.json`.

### Files

The run lives in `.ars/` inside the worktree, which ignores itself in git:

- `.ars/run.json` – config, best commit and value, iteration counter.
- `.ars/results.tsv` – columns `iter`, `commit`, `status`, `metric_median`, `metric_runs`, `best`, `delta`, `seconds`, `message`.

## Comparison

| | autoresearch-skill | [uditgoenka/autoresearch](https://github.com/uditgoenka/autoresearch) |
| --- | --- | --- |
| Who reads the metric and decides keep/revert | The `ars` CLI | The agent; `orchestrate.sh` routes and detects plateaus |
| Where experiments happen | Separate worktree and `ars/<run-id>` branch | Current branch, failures undone with `git revert` |
| Noise handling | `--repeats` median and `--min-delta` | Not mentioned in its README |
| Scope | Enforced before measuring | – |
| Commands | `init`, `step`, `status`, `finish` | Core loop plus 12 subcommands (debug, fix, security, ship and more) |
| Runtime | Standard-library Python | Bash script plus Node hooks |

Use `autoresearch-skill` when you want a trustworthy overnight metric loop on code with numbers measured by a tool. Use uditgoenka/autoresearch when you want its wider command set (debug, security, predict, reason) and orchestrated goal routing. More detail: [docs/vs-uditgoenka-autoresearch.md](docs/vs-uditgoenka-autoresearch.md).

## FAQ

- [How do I run Karpathy's autoresearch loop with Claude Code?](docs/faq/run-autoresearch-with-claude-code.md)
- [How do I stop an agent keeping noisy benchmark wins?](docs/faq/noisy-benchmark-wins.md)
- [How can an agent experiment without touching my main branch?](docs/faq/experiment-without-touching-main.md)
- [How do I pick a metric command for autoresearch?](docs/faq/pick-a-metric-command.md)
- [`fatal: not a git repository (or any of the parent directories): .git`](docs/faq/not-a-git-repository.md)

## Status

v0.1. The test suite covers the loop end to end with fake metric scripts. No long real-world run results are published yet (not yet run).

## Development

```
uv sync
uv run pytest
uv run ruff check . && uv run mypy --strict
python scripts/build_agents_block.py   # after editing SKILL.md
```

## License

MIT
