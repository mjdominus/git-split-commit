"""Pytest fixtures for git-split-commit tests."""

import subprocess
import tempfile
from pathlib import Path
from typing import Iterator

import pytest


class GitRepo:
    """Helper class for managing a temporary git repository."""

    def __init__(self, path: Path):
        self.path = path
        self._run("init")
        self._run("config", "user.name", "Test User")
        self._run("config", "user.email", "test@example.com")
        self._run("config", "commit.gpgsign", "false")

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        """Run a git command in this repository."""
        return subprocess.run(
            ["git", "-C", str(self.path)] + list(args),
            capture_output=True,
            text=True,
            check=True,
        )

    def write_file(self, filename: str, content: str) -> Path:
        """Write a file in the repository."""
        file_path = self.path / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content)
        return file_path

    def add(self, *files: str) -> None:
        """Stage files."""
        if files:
            self._run("add", *files)
        else:
            self._run("add", ".")

    def commit(self, message: str) -> str:
        """Create a commit and return its SHA."""
        self._run("commit", "-m", message)
        result = self._run("rev-parse", "HEAD")
        return result.stdout.strip()

    def get_current_commit(self) -> str:
        """Get the current commit SHA."""
        result = self._run("rev-parse", "HEAD")
        return result.stdout.strip()

    def get_current_branch(self) -> str:
        """Get the current branch name."""
        result = self._run("rev-parse", "--abbrev-ref", "HEAD")
        return result.stdout.strip()

    def checkout(self, ref: str) -> None:
        """Check out a branch or commit."""
        self._run("checkout", ref)

    def diff(self, from_ref: str, to_ref: str = "HEAD") -> str:
        """Get diff between two refs."""
        result = self._run("diff", from_ref, to_ref)
        return result.stdout

    def get_file_content(self, filename: str) -> str:
        """Get the content of a file in the repo."""
        return (self.path / filename).read_text()

    def branch_exists(self, branch_name: str) -> bool:
        """Check if a branch exists."""
        result = subprocess.run(
            ["git", "-C", str(self.path), "rev-parse", "--verify", branch_name],
            capture_output=True,
        )
        return result.returncode == 0


@pytest.fixture
def git_repo(tmp_path: Path) -> Iterator[GitRepo]:
    """Create a temporary git repository for testing."""
    repo = GitRepo(tmp_path)
    yield repo
