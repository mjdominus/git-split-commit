"""Tests for state management."""

from pathlib import Path

from git_split_commit.state import SplitCommitState


def test_save_and_load_state(tmp_path: Path):
    """Test saving and loading state."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()

    state = SplitCommitState(
        base_commit="abc123",
        original_head="def456",
        working_dir="SPLIT",
        branch_name="split-commit-test",
        chunk_files=["file1-1", "file1-2", "file2-1"],
    )

    # Save state
    state.save(git_dir)
    assert (git_dir / "split-commit-state.json").exists()

    # Load state
    loaded = SplitCommitState.load(git_dir)
    assert loaded is not None
    assert loaded.base_commit == "abc123"
    assert loaded.original_head == "def456"
    assert loaded.working_dir == "SPLIT"
    assert loaded.branch_name == "split-commit-test"
    assert loaded.chunk_files == ["file1-1", "file1-2", "file2-1"]


def test_state_exists(tmp_path: Path):
    """Test checking if state exists."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()

    assert not SplitCommitState.exists(git_dir)

    state = SplitCommitState(
        base_commit="abc123",
        original_head="def456",
        working_dir="SPLIT",
        branch_name="test",
        chunk_files=[],
    )
    state.save(git_dir)

    assert SplitCommitState.exists(git_dir)


def test_delete_state(tmp_path: Path):
    """Test deleting state."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()

    state = SplitCommitState(
        base_commit="abc123",
        original_head="def456",
        working_dir="SPLIT",
        branch_name="test",
        chunk_files=[],
    )
    state.save(git_dir)

    assert SplitCommitState.exists(git_dir)

    SplitCommitState.delete(git_dir)

    assert not SplitCommitState.exists(git_dir)


def test_load_nonexistent_state(tmp_path: Path):
    """Test loading state when none exists."""
    git_dir = tmp_path / ".git"
    git_dir.mkdir()

    loaded = SplitCommitState.load(git_dir)
    assert loaded is None
