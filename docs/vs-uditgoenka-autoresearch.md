# autoresearch-skill vs uditgoenka/autoresearch

Both projects build on [karpathy/autoresearch](https://github.com/karpathy/autoresearch): an agent modifies code, a metric decides, and the loop repeats. Credit for the idea goes there.

[uditgoenka/autoresearch](https://github.com/uditgoenka/autoresearch) is a popular MIT-licensed skill for Claude Code, Codex, OpenCode and pi. It loops modify → verify → keep/revert against a metric and adds 12 subcommands (debug, fix, security, ship, probe, scenario, predict, reason, learn, improve, evals, regression), an orchestrator and hook scripts.

`autoresearch-skill` does less on purpose and moves the loop mechanics out of the prompt and into a CLI.

| | autoresearch-skill | uditgoenka/autoresearch |
| --- | --- | --- |
| Who measures | `ars step` runs the metric and guard and decides | The agent runs verify, reads the number and decides; `orchestrate.sh` routes and detects plateaus |
| Isolation | Git worktree on branch `ars/<run-id>`; failed tries reset inside it | Experiments committed on the current branch; failures undone with `git revert` |
| Noise handling | `--repeats` median, `--min-delta` absolute or percent | Its README does not mention repeats, variance or a minimum improvement |
| Scope | Glob scope enforced before the metric runs | – |
| Size | One `SKILL.md` (about 600 words) and a small CLI | 342 files, an 867-line README; about 5–8K tokens per invocation after its v2.1 rebuild |
| Platforms | Standard-library Python on Linux, macOS and Windows; any agent that runs shell commands | Bash runtime plus Node `.cjs` hooks; hook guardrails for Claude Code and pi |

## When to pick which

- Pick **autoresearch-skill** for a long, unattended loop on one number (benchmark time, test speed, bundle size, eval score) where you want the numbers measured by a tool and your main branch left alone.
- Pick **uditgoenka/autoresearch** if you want its wider command set (debug, security, predict, reason) and orchestrated goal routing.

Facts about uditgoenka/autoresearch come from its README and file tree as of 2026-12-13.
