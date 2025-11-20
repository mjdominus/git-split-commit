#!/usr/bin/env python3
"""Manual test script for git-split-commit."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from git_split_commit.diff_parser import parse_diff, split_diff_to_files


def run_cmd(cmd, cwd=None):
    """Run a command and return output."""
    result = subprocess.run(
        cmd,
        shell=True,
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    return result


def test_diff_parser():
    """Test the diff parser."""
    print("Testing diff parser...")

    diff = """\
diff --git a/file.txt b/file.txt
index abc123..def456 100644
--- a/file.txt
+++ b/file.txt
@@ -1,3 +1,4 @@
 line 1
+added line
 line 2
 line 3
@@ -10,2 +11,3 @@
 line 10
+another line
 line 11
"""

    hunks = list(parse_diff(diff))
    assert len(hunks) == 2, f"Expected 2 hunks, got {len(hunks)}"
    assert hunks[0].file_path == "file.txt"
    assert hunks[1].file_path == "file.txt"

    print("  ✓ Parsed 2 hunks from diff")

    # Test writing to files
    with tempfile.TemporaryDirectory() as tmpdir:
        files = split_diff_to_files(diff, Path(tmpdir))
        assert len(files) == 2, f"Expected 2 files, got {len(files)}"
        assert all(f.exists() for f in files)
        print(f"  ✓ Created {len(files)} hunk files")

    print("✓ Diff parser tests passed\n")


def test_full_workflow():
    """Test the full workflow with a real git repo."""
    print("Testing full workflow...")

    with tempfile.TemporaryDirectory() as tmpdir:
        repo_path = Path(tmpdir) / "test-repo"
        repo_path.mkdir()

        # Initialize git repo
        run_cmd("git init", cwd=repo_path)
        run_cmd('git config user.name "Test User"', cwd=repo_path)
        run_cmd('git config user.email "test@example.com"', cwd=repo_path)
        run_cmd('git config commit.gpgsign false', cwd=repo_path)

        # Create initial commit
        (repo_path / "file1.txt").write_text("line 1\nline 2\nline 3\n")
        result = run_cmd("git add .", cwd=repo_path)
        print(f"  git add result: returncode={result.returncode}")
        if result.returncode != 0:
            print(f"    stderr: {result.stderr}")
        result = run_cmd("git commit -m 'Initial commit'", cwd=repo_path)
        print(f"  git commit result: returncode={result.returncode}")
        if result.returncode != 0:
            print(f"    stderr: {result.stderr}")
        result = run_cmd("git rev-parse HEAD", cwd=repo_path)
        base_commit = result.stdout.strip()
        if not base_commit or base_commit == "HEAD":
            print(f"  ERROR: Failed to get base commit SHA")
            print(f"  git rev-parse output: '{result.stdout}'")
            print(f"  git rev-parse stderr: '{result.stderr}'")
            return False
        print(f"  Created base commit: {base_commit[:8]}")

        # Make changes
        (repo_path / "file1.txt").write_text("line 0\nline 1\nline 2\nline 3\nline 4\n")
        (repo_path / "file2.txt").write_text("new file\n")
        run_cmd("git add .", cwd=repo_path)
        run_cmd("git commit -m 'Multiple changes'", cwd=repo_path)
        print("  Created commit with changes")

        # Run git-split-commit --from
        # Set PYTHONPATH to include src directory
        src_path = Path(__file__).parent / "src"
        env = os.environ.copy()
        env['PYTHONPATH'] = str(src_path)
        result = subprocess.run(
            ['python', '-m', 'git_split_commit', '--from', base_commit],
            cwd=repo_path,
            capture_output=True,
            text=True,
            env=env,
        )

        if result.returncode != 0:
            print(f"  ERROR: git-split-commit --from failed")
            print(f"  stdout: {result.stdout}")
            print(f"  stderr: {result.stderr}")
            print(f"  base_commit was: {base_commit}")
            print(f"  Current git status:")
            st = run_cmd("git status", cwd=repo_path)
            print(f"  {st.stdout}")
            return False

        print(f"  ✓ git-split-commit --from succeeded")

        # Check SPLIT directory exists
        split_dir = repo_path / "SPLIT"
        if not split_dir.exists():
            print(f"  ERROR: SPLIT directory not created")
            return False

        hunks = [f for f in split_dir.iterdir() if f.is_file()]
        print(f"  ✓ Created {len(hunks)} hunk files in SPLIT/")

        # Organize hunks
        commit1_dir = split_dir / "01-changes"
        commit1_dir.mkdir()

        for hunk in hunks:
            hunk.rename(commit1_dir / hunk.name)

        (commit1_dir / ".message").write_text("Reorganized changes")
        print("  ✓ Organized hunks into subdirectory")

        # Run git-split-commit --commit
        result = subprocess.run(
            ['python', '-m', 'git_split_commit', '--commit'],
            cwd=repo_path,
            capture_output=True,
            text=True,
            env=env,
        )

        if result.returncode != 0:
            print(f"  ERROR: git-split-commit --commit failed")
            print(f"  stdout: {result.stdout}")
            print(f"  stderr: {result.stderr}")
            return False

        print(f"  ✓ git-split-commit --commit succeeded")

        # Verify SPLIT was cleaned up
        if split_dir.exists():
            print(f"  ERROR: SPLIT directory still exists")
            return False

        print("  ✓ SPLIT directory cleaned up")

        # Check commits were created
        result = run_cmd(f"git log --oneline {base_commit}..HEAD", cwd=repo_path)
        if "Reorganized changes" not in result.stdout:
            print(f"  ERROR: Expected commit not found")
            print(f"  Log: {result.stdout}")
            return False

        print("  ✓ Commits created successfully")

    print("✓ Full workflow test passed\n")
    return True


def test_abort():
    """Test the abort functionality."""
    print("Testing --abort...")

    with tempfile.TemporaryDirectory() as tmpdir:
        repo_path = Path(tmpdir) / "test-repo"
        repo_path.mkdir()

        # Initialize git repo
        run_cmd("git init", cwd=repo_path)
        run_cmd('git config user.name "Test User"', cwd=repo_path)
        run_cmd('git config user.email "test@example.com"', cwd=repo_path)
        run_cmd('git config commit.gpgsign false', cwd=repo_path)

        # Create commits
        (repo_path / "file.txt").write_text("original\n")
        run_cmd("git add . && git commit -m 'Base'", cwd=repo_path)
        result = run_cmd("git rev-parse HEAD", cwd=repo_path)
        base = result.stdout.strip()

        (repo_path / "file.txt").write_text("modified\n")
        run_cmd("git add . && git commit -m 'Changes'", cwd=repo_path)

        # Start session
        src_path = Path(__file__).parent / "src"
        env = os.environ.copy()
        env['PYTHONPATH'] = str(src_path)
        result = subprocess.run(
            ['python', '-m', 'git_split_commit', '--from', base],
            cwd=repo_path,
            capture_output=True,
            text=True,
            env=env,
        )

        if result.returncode != 0:
            print(f"  ERROR: --from failed")
            return False

        print("  ✓ Started split-commit session")

        # Abort
        result = subprocess.run(
            ['python', '-m', 'git_split_commit', '--abort'],
            cwd=repo_path,
            capture_output=True,
            text=True,
            env=env,
        )

        if result.returncode != 0:
            print(f"  ERROR: --abort failed")
            print(f"  stderr: {result.stderr}")
            return False

        print("  ✓ Aborted session")

        # Check cleanup
        if (repo_path / "SPLIT").exists():
            print(f"  ERROR: SPLIT directory not cleaned up")
            return False

        if (repo_path / ".git" / "split-commit-state.json").exists():
            print(f"  ERROR: State file not cleaned up")
            return False

        print("  ✓ Cleanup successful")

    print("✓ Abort test passed\n")
    return True


if __name__ == "__main__":
    print("=" * 60)
    print("Manual Test Suite for git-split-commit")
    print("=" * 60)
    print()

    try:
        test_diff_parser()
        success = test_full_workflow()
        if not success:
            sys.exit(1)

        success = test_abort()
        if not success:
            sys.exit(1)

        print("=" * 60)
        print("All tests passed!")
        print("=" * 60)

    except Exception as e:
        print(f"\n✗ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
