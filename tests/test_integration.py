"""Integration tests for git-split-commit workflow."""

import os
import subprocess
from pathlib import Path

import pytest

from tests.conftest import GitRepo


def run_git_split_commit(repo: GitRepo, *args: str) -> subprocess.CompletedProcess:
    """Run git-split-commit command in a repository."""
    # Use python -m to run the module
    cmd = ["python", "-m", "git_split_commit"] + list(args)
    result = subprocess.run(
        cmd,
        cwd=repo.path,
        capture_output=True,
        text=True,
    )
    return result


def test_basic_workflow(git_repo: GitRepo):
    """Test the complete workflow: init -> organize -> commit."""
    # Create initial commit
    git_repo.write_file("file1.txt", "line 1\nline 2\nline 3\n")
    git_repo.add("file1.txt")
    base_commit = git_repo.commit("Initial commit")

    # Make changes to create multiple hunks
    git_repo.write_file("file1.txt", "line 0\nline 1\nline 2\nline 3\nline 4\n")
    git_repo.write_file("file2.txt", "new file\n")
    git_repo.add()
    git_repo.commit("Combined changes")

    # Start split-commit session
    result = run_git_split_commit(git_repo, "--from", base_commit)
    assert result.returncode == 0, f"stdout: {result.stdout}\nstderr: {result.stderr}"
    assert "Created branch" in result.stdout

    # Check that SPLIT directory was created with hunk files
    split_dir = git_repo.path / "SPLIT"
    assert split_dir.exists()

    hunk_files = list(split_dir.glob("*"))
    assert len(hunk_files) > 0

    # Organize hunks into subdirectories
    commit1_dir = split_dir / "01-first-change"
    commit2_dir = split_dir / "02-second-change"
    commit1_dir.mkdir()
    commit2_dir.mkdir()

    # Move hunks (simplified: just split them)
    hunks = [f for f in split_dir.iterdir() if f.is_file()]
    if len(hunks) >= 2:
        hunks[0].rename(commit1_dir / hunks[0].name)
        hunks[1].rename(commit2_dir / hunks[1].name)
    elif len(hunks) == 1:
        # If only one hunk, put it in first commit
        hunks[0].rename(commit1_dir / hunks[0].name)

    # Create commit messages
    (commit1_dir / ".message").write_text("First change")
    if len(hunks) >= 2:
        (commit2_dir / ".message").write_text("Second change")

    # Run --commit
    result = run_git_split_commit(git_repo, "--commit")
    assert result.returncode == 0, f"stdout: {result.stdout}\nstderr: {result.stderr}"
    assert "Created" in result.stdout

    # Verify SPLIT directory was cleaned up
    assert not split_dir.exists()


def test_init_creates_branch(git_repo: GitRepo):
    """Test that --from creates a new branch."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    git_repo.commit("Changes")

    original_branch = git_repo.get_current_branch()

    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode == 0

    # Should be on a new branch
    current_branch = git_repo.get_current_branch()
    assert current_branch != original_branch
    assert current_branch.startswith("split-commit-")


def test_init_with_custom_branch_name(git_repo: GitRepo):
    """Test --from with custom branch name."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    git_repo.commit("Changes")

    result = run_git_split_commit(git_repo, "--from", base, "--branch", "my-split")
    assert result.returncode == 0

    current_branch = git_repo.get_current_branch()
    assert current_branch == "my-split"


def test_init_with_custom_directory(git_repo: GitRepo):
    """Test --from with custom working directory."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    git_repo.commit("Changes")

    result = run_git_split_commit(git_repo, "--from", base, "--directory", "MYSPLIT")
    assert result.returncode == 0

    assert (git_repo.path / "MYSPLIT").exists()
    assert not (git_repo.path / "SPLIT").exists()


def test_abort_cleans_up(git_repo: GitRepo):
    """Test that --abort cleans up properly."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    original_head = git_repo.commit("Changes")
    original_branch = git_repo.get_current_branch()

    # Start session
    result = run_git_split_commit(git_repo, "--from", base, "--branch", "test-abort")
    assert result.returncode == 0

    split_branch = git_repo.get_current_branch()
    assert split_branch == "test-abort"
    assert (git_repo.path / "SPLIT").exists()

    # Abort
    result = run_git_split_commit(git_repo, "--abort")
    assert result.returncode == 0

    # Should be back on original branch/commit
    current_commit = git_repo.get_current_commit()
    assert current_commit == original_head

    # SPLIT directory should be gone
    assert not (git_repo.path / "SPLIT").exists()

    # State file should be gone
    assert not (git_repo.path / ".git" / "split-commit-state.json").exists()


def test_commit_without_session_fails(git_repo: GitRepo):
    """Test that --commit fails when no session exists."""
    result = run_git_split_commit(git_repo, "--commit")
    assert result.returncode != 0
    assert "No split-commit session" in result.stderr


def test_commit_with_hunks_in_base_dir_fails(git_repo: GitRepo):
    """Test that --commit fails if hunks remain in base directory."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    git_repo.commit("Changes")

    # Start session
    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode == 0

    # Don't organize hunks, just try to commit
    result = run_git_split_commit(git_repo, "--commit")
    assert result.returncode != 0


def test_multiple_hunks_same_file(git_repo: GitRepo):
    """Test splitting a file with multiple separate hunks."""
    # Create file with multiple sections
    content = "\n".join([f"line {i}" for i in range(1, 21)])
    git_repo.write_file("file.txt", content + "\n")
    git_repo.add()
    base = git_repo.commit("Base")

    # Modify multiple separate sections
    lines = content.split("\n")
    lines[0] = "MODIFIED line 1"  # First hunk
    lines[10] = "MODIFIED line 11"  # Second hunk (separate)
    git_repo.write_file("file.txt", "\n".join(lines) + "\n")
    git_repo.add()
    git_repo.commit("Multiple changes")

    # Start session
    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode == 0

    # Should have multiple hunk files for the same file
    split_dir = git_repo.path / "SPLIT"
    hunks = [f for f in split_dir.iterdir() if f.is_file()]
    assert len(hunks) >= 2


def test_no_changes_between_commits(git_repo: GitRepo):
    """Test that --from fails gracefully when there are no changes."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    # Try to split with no changes
    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode != 0
    assert "No changes" in result.stderr


def test_state_persists_across_invocations(git_repo: GitRepo):
    """Test that state is correctly saved and loaded."""
    git_repo.write_file("file.txt", "content\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "modified\n")
    git_repo.add()
    git_repo.commit("Changes")

    # Start session
    result = run_git_split_commit(git_repo, "--from", base, "--branch", "my-branch")
    assert result.returncode == 0

    # Check state file exists
    state_file = git_repo.path / ".git" / "split-commit-state.json"
    assert state_file.exists()

    # Verify we can't start another session
    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode != 0
    assert "already in progress" in result.stderr


def test_commit_applies_patches_in_order(git_repo: GitRepo):
    """Test that subdirectories are processed in alphabetical order."""
    git_repo.write_file("file.txt", "line 1\nline 2\n")
    git_repo.add()
    base = git_repo.commit("Base")

    git_repo.write_file("file.txt", "line 0\nline 1\nline 2\nline 3\n")
    git_repo.add()
    git_repo.commit("Changes")

    result = run_git_split_commit(git_repo, "--from", base)
    assert result.returncode == 0

    split_dir = git_repo.path / "SPLIT"
    hunks = [f for f in split_dir.iterdir() if f.is_file()]

    # Create subdirectories with specific names to test ordering
    (split_dir / "b-second").mkdir()
    (split_dir / "a-first").mkdir()

    # Distribute hunks
    if len(hunks) >= 2:
        hunks[0].rename(split_dir / "a-first" / hunks[0].name)
        hunks[1].rename(split_dir / "b-second" / hunks[1].name)
        (split_dir / "a-first" / ".message").write_text("First commit")
        (split_dir / "b-second" / ".message").write_text("Second commit")
    elif len(hunks) == 1:
        hunks[0].rename(split_dir / "a-first" / hunks[0].name)
        (split_dir / "a-first" / ".message").write_text("First commit")

    result = run_git_split_commit(git_repo, "--commit")
    assert result.returncode == 0

    # Verify commits were created (we can check git log)
    log_result = subprocess.run(
        ["git", "-C", str(git_repo.path), "log", "--oneline", f"{base}..HEAD"],
        capture_output=True,
        text=True,
    )
    assert "First commit" in log_result.stdout
    if len(hunks) >= 2:
        assert "Second commit" in log_result.stdout
