# How do I run Karpathy's autoresearch loop with Claude Code?

1. Install the CLI: `uv tool install git+https://github.com/NHTanvir/autoresearch-skill` (or `uv tool install autoresearch-skill` once it is on PyPI).
2. Copy `skills/autoresearch/` into `~/.claude/skills/` or your project's `.claude/skills/`.
3. Commit or stash your changes so the working tree is clean.
4. Ask Claude Code: "Use autoresearch to lower the time printed by `python bench.py`. Only change `src/`, keep `pytest -q` passing, 20 tries."

The skill tells Claude to confirm the setup once, run `ars init`, then make one change at a time in the run worktree and call `ars step -m "..."` after each. `ars` decides keep or discard. At the end Claude runs `ars finish` and shows you the summary and the merge command.

Codex and other agents work the same way with [`dist/AGENTS.block.md`](../../dist/AGENTS.block.md) pasted into `AGENTS.md`.
