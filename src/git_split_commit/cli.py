"""Command-line interface for git-split-commit."""

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import NoReturn

from .diff_parser import split_diff_to_files
from .git_util import (
    GitError,
    add_all,
    apply_patch,
    checkout_branch,
    commit,
    create_branch,
    get_current_branch,
    get_current_commit,
    get_diff,
    get_git_dir,
    is_git_repo,
    resolve_commit,
)
from .state import SplitCommitState


def error(message: str) -> NoReturn:
    """Print error message and exit."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def cmd_init(args: argparse.Namespace) -> None:
    """Initialize a split-commit session."""
    # Check if already in a session
    if SplitCommitState.exists():
        error("A split-commit session is already in progress. Use --abort to cancel it.")

    # Get current state
    original_head = get_current_commit()
    original_branch = get_current_branch()

    # Resolve base commit
    try:
        base_commit = resolve_commit(args.from_commit)
    except GitError:
        error(f"Could not resolve commit: {args.from_commit}")

    # Generate branch name
    if args.branch:
        branch_name = args.branch
    else:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        branch_name = f"split-commit-{timestamp}"

    # Set up working directory
    working_dir = Path(args.directory)

    # Create branch at base commit
    try:
        create_branch(branch_name, base_commit)
    except GitError as e:
        error(f"Failed to create branch '{branch_name}': {e}")

    print(f"Created branch '{branch_name}' at {base_commit[:8]}")

    # Get the diff between base and original HEAD
    try:
        diff_text = get_diff(base_commit, original_head)
    except GitError as e:
        error(f"Failed to get diff: {e}")

    if not diff_text.strip():
        # Clean up branch if no changes
        checkout_branch(original_branch or original_head)
        error("No changes to split between base and HEAD")

    # Split diff into hunk files
    try:
        hunk_files = split_diff_to_files(diff_text, working_dir)
    except Exception as e:
        # Clean up on failure
        checkout_branch(original_branch or original_head)
        error(f"Failed to split diff: {e}")

    print(f"Created {len(hunk_files)} hunk files in {working_dir}/")

    # Save state
    state = SplitCommitState(
        base_commit=base_commit,
        original_head=original_head,
        working_dir=str(working_dir),
        branch_name=branch_name,
        chunk_files=[str(f.name) for f in hunk_files],
    )
    state.save()

    print("\nNext steps:")
    print(f"  1. Review hunk files in {working_dir}/")
    print(f"  2. Create subdirectories and move hunks into them")
    print(f"  3. Optionally create .message files in subdirectories")
    print(f"  4. Run: git split-commit --commit")


def cmd_commit(args: argparse.Namespace) -> None:
    """Create commits from organized hunk files."""
    # Load state
    state = SplitCommitState.load()
    if state is None:
        error("No split-commit session in progress. Use --from BASE to start one.")

    working_dir = Path(state.working_dir)
    if not working_dir.exists():
        error(f"Working directory {working_dir} does not exist")

    # Find subdirectories
    subdirs = sorted([d for d in working_dir.iterdir() if d.is_dir()])

    if not subdirs:
        error(f"No subdirectories found in {working_dir}/. Create subdirectories and move hunks into them.")

    # Check for uncommitted hunks in base directory
    base_hunks = [f for f in working_dir.iterdir() if f.is_file() and not f.name.startswith(".")]
    if base_hunks:
        error(f"Found {len(base_hunks)} hunk file(s) in {working_dir}/ that haven't been moved to subdirectories. "
              f"Move them to subdirectories or delete them.")

    # Process each subdirectory
    commits_created = []
    for subdir in subdirs:
        print(f"\nProcessing {subdir.name}/...")

        # Find hunk files
        hunk_files = sorted([f for f in subdir.iterdir() if f.is_file() and not f.name.startswith(".")])
        if not hunk_files:
            print(f"  Skipping {subdir.name}/ (no hunk files)")
            continue

        print(f"  Found {len(hunk_files)} hunk file(s)")

        # Read message file if it exists
        message_file = subdir / ".message"
        if message_file.exists():
            commit_message = message_file.read_text().strip()
            print(f"  Using message from .message file")
        else:
            commit_message = None

        # Combine hunks into a single patch
        patch_parts = []
        for hunk_file in hunk_files:
            patch_parts.append(hunk_file.read_text())

        combined_patch = "\n".join(patch_parts)

        # Verify patch applies cleanly (dry run)
        try:
            apply_patch(combined_patch, check_only=True)
        except GitError as e:
            error(f"Patch from {subdir.name}/ does not apply cleanly:\n{e}\n\n"
                  f"The --commit operation has been aborted. No commits were created.\n"
                  f"Please fix the hunks and try again.")

        # Apply the patch
        try:
            apply_patch(combined_patch)
        except GitError as e:
            error(f"Failed to apply patch from {subdir.name}/:\n{e}")

        # Stage the changes
        try:
            add_all()
        except GitError as e:
            error(f"Failed to stage changes: {e}")

        # Create commit
        if commit_message:
            try:
                commit_sha = commit(commit_message)
                print(f"  Created commit {commit_sha[:8]}: {commit_message.splitlines()[0][:50]}")
                commits_created.append(commit_sha)
            except GitError as e:
                error(f"Failed to create commit: {e}")
        else:
            # No message file, open editor
            try:
                # Use git commit without -m to open editor
                import subprocess
                result = subprocess.run(["git", "commit"], check=False)
                if result.returncode != 0:
                    error("Commit was aborted")
                commit_sha = get_current_commit()
                print(f"  Created commit {commit_sha[:8]}")
                commits_created.append(commit_sha)
            except Exception as e:
                error(f"Failed to create commit: {e}")

    # Clean up
    print(f"\n✓ Created {len(commits_created)} commit(s)")
    print(f"Cleaning up {working_dir}/...")
    shutil.rmtree(working_dir)
    SplitCommitState.delete()

    print(f"\n✓ Split-commit session complete!")
    print(f"You are now on branch '{state.branch_name}'")
    print(f"Original HEAD was: {state.original_head[:8]}")


def cmd_abort(args: argparse.Namespace) -> None:
    """Abort a split-commit session."""
    state = SplitCommitState.load()
    if state is None:
        error("No split-commit session in progress.")

    working_dir = Path(state.working_dir)

    # Return to original state
    current_branch = get_current_branch()
    if current_branch == state.branch_name:
        # We're on the split-commit branch, go back to original
        try:
            checkout_branch(state.original_head)
        except GitError:
            # Original might have been detached HEAD
            from .git_util import reset_hard
            reset_hard(state.original_head)

        # Try to delete the split-commit branch
        try:
            from .git_util import delete_branch
            delete_branch(state.branch_name, force=True)
            print(f"Deleted branch '{state.branch_name}'")
        except GitError:
            print(f"Warning: Could not delete branch '{state.branch_name}'", file=sys.stderr)

    # Clean up working directory
    if working_dir.exists():
        shutil.rmtree(working_dir)
        print(f"Removed {working_dir}/")

    # Remove state
    SplitCommitState.delete()

    print("Split-commit session aborted.")


def main() -> None:
    """Main entry point for git-split-commit."""
    parser = argparse.ArgumentParser(
        prog="git-split-commit",
        description="Break a git commit into multiple smaller commits",
    )

    # Subcommand-style arguments
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--from",
        dest="from_commit",
        metavar="BASE",
        help="Start a new split-commit session from BASE commit",
    )
    group.add_argument(
        "--commit",
        action="store_true",
        help="Create commits from organized hunks",
    )
    group.add_argument(
        "--abort",
        action="store_true",
        help="Abort the current split-commit session",
    )

    # Options for --from
    parser.add_argument(
        "--directory",
        "-d",
        default="SPLIT",
        help="Working directory for hunk files (default: SPLIT)",
    )
    parser.add_argument(
        "--branch",
        "-b",
        help="Branch name to create (default: split-commit-TIMESTAMP)",
    )

    args = parser.parse_args()

    # Check we're in a git repo
    if not is_git_repo():
        error("Not in a git repository")

    try:
        if args.from_commit:
            cmd_init(args)
        elif args.commit:
            cmd_commit(args)
        elif args.abort:
            cmd_abort(args)
    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        sys.exit(130)
    except GitError as e:
        error(str(e))


if __name__ == "__main__":
    main()
