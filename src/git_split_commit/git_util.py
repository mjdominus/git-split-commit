"""Git utility functions using subprocess."""

import subprocess
from pathlib import Path
from typing import Optional


class GitError(Exception):
    """Raised when a git operation fails."""
    pass


def run_git(*args: str, check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    """Run a git command and return the result."""
    cmd = ["git"] + list(args)
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture,
            text=True,
            check=check,
        )
        return result
    except subprocess.CalledProcessError as e:
        stderr = e.stderr if e.stderr else ""
        stdout = e.stdout if e.stdout else ""
        raise GitError(f"Git command failed: {' '.join(cmd)}\nStderr: {stderr}\nStdout: {stdout}") from e


def get_current_branch() -> Optional[str]:
    """Get the name of the current branch, or None if detached HEAD."""
    result = run_git("rev-parse", "--abbrev-ref", "HEAD")
    branch = result.stdout.strip()
    return branch if branch != "HEAD" else None


def get_current_commit() -> str:
    """Get the SHA of the current commit."""
    result = run_git("rev-parse", "HEAD")
    return result.stdout.strip()


def resolve_commit(ref: str) -> str:
    """Resolve a ref (branch, tag, SHA) to a full commit SHA."""
    result = run_git("rev-parse", ref)
    return result.stdout.strip()


def create_branch(branch_name: str, start_point: str) -> None:
    """Create a new branch at the given commit."""
    run_git("checkout", "-b", branch_name, start_point)


def checkout_branch(branch_name: str) -> None:
    """Check out an existing branch."""
    run_git("checkout", branch_name)


def get_diff(from_commit: str, to_commit: str = "HEAD") -> str:
    """Get the diff between two commits."""
    result = run_git("diff", from_commit, to_commit)
    return result.stdout


def apply_patch(patch_content: str, check_only: bool = False) -> None:
    """Apply a patch using git apply."""
    args = ["apply"]
    if check_only:
        args.append("--check")

    result = subprocess.run(
        ["git"] + args,
        input=patch_content,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise GitError(f"Failed to apply patch:\n{result.stderr}")


def add_all() -> None:
    """Stage all changes in the working tree."""
    run_git("add", "-A")


def commit(message: str, allow_empty: bool = False) -> str:
    """Create a commit with the given message."""
    args = ["commit", "--no-gpg-sign", "-m", message]
    if allow_empty:
        args.append("--allow-empty")

    run_git(*args)
    return get_current_commit()


def is_git_repo() -> bool:
    """Check if we're in a git repository."""
    result = run_git("rev-parse", "--git-dir", check=False)
    return result.returncode == 0


def get_git_dir() -> Path:
    """Get the path to the .git directory."""
    result = run_git("rev-parse", "--git-dir")
    return Path(result.stdout.strip())


def reset_hard(commit: str) -> None:
    """Reset to a specific commit (hard reset)."""
    run_git("reset", "--hard", commit)


def delete_branch(branch_name: str, force: bool = False) -> None:
    """Delete a branch."""
    args = ["branch", "-D" if force else "-d", branch_name]
    run_git(*args)
