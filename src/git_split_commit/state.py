"""State management for git-split-commit sessions."""

import json
from pathlib import Path
from typing import Optional


class SplitCommitState:
    """Manages the state of a git-split-commit session."""

    STATE_FILE = ".git/split-commit-state.json"

    def __init__(
        self,
        base_commit: str,
        original_head: str,
        working_dir: str,
        branch_name: str,
        chunk_files: list[str],
    ):
        self.base_commit = base_commit
        self.original_head = original_head
        self.working_dir = working_dir
        self.branch_name = branch_name
        self.chunk_files = chunk_files

    def save(self, git_dir: Path = Path(".git")) -> None:
        """Save state to .git/split-commit-state.json."""
        state_path = git_dir / "split-commit-state.json"
        data = {
            "base_commit": self.base_commit,
            "original_head": self.original_head,
            "working_dir": self.working_dir,
            "branch_name": self.branch_name,
            "chunk_files": self.chunk_files,
        }
        state_path.write_text(json.dumps(data, indent=2))

    @classmethod
    def load(cls, git_dir: Path = Path(".git")) -> Optional["SplitCommitState"]:
        """Load state from .git/split-commit-state.json."""
        state_path = git_dir / "split-commit-state.json"
        if not state_path.exists():
            return None

        data = json.loads(state_path.read_text())
        return cls(
            base_commit=data["base_commit"],
            original_head=data["original_head"],
            working_dir=data["working_dir"],
            branch_name=data["branch_name"],
            chunk_files=data["chunk_files"],
        )

    @classmethod
    def exists(cls, git_dir: Path = Path(".git")) -> bool:
        """Check if a split-commit session is active."""
        state_path = git_dir / "split-commit-state.json"
        return state_path.exists()

    @classmethod
    def delete(cls, git_dir: Path = Path(".git")) -> None:
        """Delete the state file."""
        state_path = git_dir / "split-commit-state.json"
        if state_path.exists():
            state_path.unlink()
