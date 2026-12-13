# How can an agent experiment without touching my main branch?

`ars init` creates a separate git worktree (by default `../<repo>-ars-<run-id>`) on a new branch `ars/<run-id>`. The agent works only there.

- Your working tree and current branch are never changed.
- Each kept change is one commit on `ars/<run-id>`.
- A failed try is reset inside the worktree with `git reset --hard` to the best commit, so the branch has no revert commits.
- `ars` never pushes or merges.

When the run ends, `ars finish` lists the kept commits and prints `git merge ars/<run-id>` and a `git cherry-pick` range. You review and merge when you choose. `ars finish --cleanup` removes the worktree and keeps the branch.
