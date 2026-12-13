# `fatal: not a git repository (or any of the parent directories): .git`

`ars init` needs a git repository because every try is a commit on a separate branch in a git worktree. If you run it outside one, it stops with exit code 2:

```
ars: not a git repository: fatal: not a git repository (or any of the parent directories): .git
```

Fix it by running `ars init` from inside your project, or by creating a repository first:

```
git init
git add -A
git commit -m "Initial commit"
```

Related messages:

- `the repository has no commits yet` – make a first commit; the baseline needs one.
- `working tree has uncommitted changes` – commit or stash them, so the baseline matches a commit.
- `no ars run found here` from `ars step`, `status` or `finish` – run them inside the run worktree printed by `ars init`, or pass `-C <worktree>`.
