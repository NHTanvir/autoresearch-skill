"""Thin wrappers around the git commands ars needs."""

from __future__ import annotations

import subprocess
from pathlib import Path


class GitError(Exception):
    pass


def git(args: list[str], cwd: Path) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise GitError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def repo_root(cwd: Path) -> Path:
    return Path(git(["rev-parse", "--show-toplevel"], cwd).strip())


def head(cwd: Path) -> str:
    return git(["rev-parse", "HEAD"], cwd).strip()


def branch_exists(cwd: Path, branch: str) -> bool:
    try:
        git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], cwd)
    except GitError:
        return False
    return True


def changed_files(cwd: Path) -> list[str]:
    """Paths that differ from HEAD, including untracked files, as posix paths."""
    out = git(["status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames"], cwd)
    paths = []
    for entry in out.split("\0"):
        if len(entry) < 4:
            continue
        path = entry[3:]
        if path == ".ars" or path.startswith(".ars/"):
            continue
        paths.append(path)
    return sorted(set(paths))


def is_dirty(cwd: Path) -> bool:
    return bool(changed_files(cwd))


def add_worktree(repo: Path, path: Path, branch: str, commit: str) -> None:
    git(["worktree", "add", "-q", "-b", branch, str(path), commit], repo)


def remove_worktree(repo: Path, path: Path) -> None:
    git(["worktree", "remove", "--force", str(path)], repo)


def delete_branch(repo: Path, branch: str) -> None:
    git(["branch", "-q", "-D", branch], repo)


def commit_all(cwd: Path, message: str) -> str:
    git(["add", "-A", "--", ".", ":(exclude).ars"], cwd)
    git(["-c", "commit.gpgsign=false", "commit", "-q", "--no-verify", "-m", message], cwd)
    return head(cwd)


def soft_reset(cwd: Path, commit: str) -> None:
    git(["reset", "-q", "--soft", commit], cwd)


def reset_to(cwd: Path, commit: str) -> None:
    git(["reset", "-q", "--hard", commit], cwd)
    git(["clean", "-fdq", "-e", ".ars"], cwd)


def commits_between(cwd: Path, base: str, tip: str) -> list[tuple[str, str]]:
    out = git(["log", "--reverse", "--format=%h%x09%s", f"{base}..{tip}"], cwd)
    result = []
    for line in out.splitlines():
        sha, _, subject = line.partition("\t")
        result.append((sha, subject))
    return result
