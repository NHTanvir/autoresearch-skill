---
name: autoresearch
description: Run a Karpathy-style keep-or-discard experiment loop on code with the `ars` CLI. Use when the user wants to improve a measurable number (benchmark time, test speed, bundle size, eval score, memory) by trying many small changes, often unattended or "overnight". `ars` measures every try and keeps only real wins in an isolated git worktree.
---

# Autoresearch loop with `ars`

You edit code. `ars` measures, decides and records. Never report a metric yourself; the number in `ars` output is the only number that counts.

## 1. Set up (confirm once with the user)

Agree on these before starting, then do not ask again during the loop:

- **Metric command** – prints the number, e.g. `python bench.py`. Run it once by hand first to check it works and how long it takes.
- **Direction** – `min` (time, size, loss) or `max` (score, throughput).
- **Scope** – globs you may change, e.g. `src/**`. Never include the benchmark or the tests.
- **Guard** – a command that must pass for a keep, usually the test suite (`pytest -q`, `npm test`).
- **Noise** – if two runs of the metric differ, use `--repeats 3` and a `--min-delta` larger than the noise (e.g. `2%`).
- **Budget** – maximum number of steps.

The main working tree must be clean. Then run, from the repo:

```
ars init --metric "python bench.py" --direction min --scope "src/**" \
  --guard "pytest -q" --repeats 3 --min-delta 2% --budget 20
```

It prints the worktree path. **Work only in that worktree** from now on.

## 2. Loop

Repeat until the budget is spent or the user stops you:

1. Read `.ars/results.tsv` (or run `ars status`) to see what was tried and what won.
2. Form one hypothesis. Make **one focused change** inside the scope.
3. Run `ars step -m "<what you tried, one line>"` in the worktree.
4. Read the one-line verdict and continue:
   - `keep` – the change is committed and is the new best. Build on it.
   - `discard` – not better by enough. The worktree was reset to the best. Try something else.
   - `scope` – you touched files outside the scope. Reset, metric not run. Stay inside the scope.
   - `guard` – the metric improved but the guard failed. Reset. Do not weaken tests to get past it.
   - `crash` – the metric command failed or timed out. Reset. Fix the idea, not the benchmark.
5. If `ars` prints `plateau`, stop making small tweaks of the same idea; try a different approach, or stop early and tell the user.

Exit codes: `0` step evaluated, `2` usage or repo problem (read the message), `3` budget spent (go to step 3), `1` internal error (stop and report).

## 3. Finish

Run `ars finish` and give the user its summary: baseline, best, kept commits and the merge command. Add `--cleanup` only if the user agrees to remove the worktree; the branch `ars/<run-id>` is always kept.

## Rules

- Never run `git reset`, `git checkout`, `git revert`, `git stash` or `git clean` in the worktree. `ars step` handles all resets.
- Never edit, delete or commit anything under `.ars/`.
- Never edit the metric command, the benchmark, the guard or the tests to make the number better.
- Never push, merge or touch the user's main branch. Merging is the user's decision.
- Do not commit yourself; `ars step` commits. If you did, `ars step` folds your commits into the step.
- One change per step, so each verdict tells you something. Write a clear `-m` message; it is the run log.
- If the metric looks wrong (no number, huge swings), stop and ask the user instead of looping on it.
