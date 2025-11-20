"""Manage the git-split-commit workflow.

This module handles the workflow of:
1. Splitting a patch into chunks
2. Organizing chunks into subdirectories (one per commit)
3. Applying chunks and creating commits from subdirectories
"""

import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Dict
import shutil
import json

from .patch_splitter import split_patch


class CommitManager:
    """Manages the split-commit workflow."""

    def __init__(self, work_dir: Path = Path("SPLIT")):
        """Initialize the commit manager.

        Args:
            work_dir: Working directory for split chunks (default: SPLIT)
        """
        self.work_dir = Path(work_dir)
        self.state_file = Path(".git") / "split-commit-state.json"

    def init(self, patch_source: Optional[str] = None) -> List[str]:
        """Initialize a new split-commit session.

        Args:
            patch_source: Optional path to patch file, or None to generate from working tree

        Returns:
            List of created chunk files
        """
        # Create work directory
        if self.work_dir.exists():
            print(f"Error: {self.work_dir} already exists.", file=sys.stderr)
            print("Use --abort to clean up existing session.", file=sys.stderr)
            sys.exit(1)

        self.work_dir.mkdir(parents=True, exist_ok=True)

        # Generate or use provided patch
        if patch_source is None:
            patch_file = self.work_dir / "original.patch"
            self._generate_patch(patch_file)
        else:
            patch_file = Path(patch_source)

        # Split the patch
        chunk_files = split_patch(patch_file, self.work_dir)

        # Save state
        self._save_state({
            "work_dir": str(self.work_dir),
            "patch_file": str(patch_file),
            "chunk_count": len(chunk_files),
        })

        return chunk_files

    def commit(self) -> int:
        """Process organized chunks and create commits.

        Returns:
            Number of commits created
        """
        if not self.work_dir.exists():
            print(f"Error: {self.work_dir} does not exist.", file=sys.stderr)
            print("No split-commit session in progress.", file=sys.stderr)
            sys.exit(1)

        # Find subdirectories (each represents a commit)
        subdirs = [d for d in self.work_dir.iterdir()
                   if d.is_dir() and not d.name.startswith('.')]

        if not subdirs:
            print(f"No subdirectories found in {self.work_dir}.", file=sys.stderr)
            print("Organize chunk files into subdirectories, one per commit.", file=sys.stderr)
            return 0

        commits_created = 0

        for subdir in sorted(subdirs):
            # Find patch files in this subdirectory
            patch_files = sorted([f for f in subdir.iterdir()
                                 if f.is_file() and not f.name.startswith('MESSAGE')])

            if not patch_files:
                print(f"Skipping {subdir.name}: no patch files", file=sys.stderr)
                continue

            # Check for MESSAGE file
            message_file = subdir / "MESSAGE"
            message = None
            if message_file.exists():
                with open(message_file, 'r', encoding='utf-8') as f:
                    message = f.read().strip()

            # Apply patches
            print(f"Processing {subdir.name}...")
            for patch_file in patch_files:
                self._apply_patch(patch_file)

            # Create commit
            self._create_commit(message)
            commits_created += 1

            # Remove subdirectory
            shutil.rmtree(subdir)

        # Check if any patch files remain in base directory
        remaining_patches = [f for f in self.work_dir.iterdir()
                            if f.is_file() and not f.name.startswith('.')]

        if not remaining_patches:
            # Clean up - all done
            self.abort()
            print(f"\nCompleted: {commits_created} commit(s) created.")
        else:
            print(f"\n{commits_created} commit(s) created.")
            print(f"{len(remaining_patches)} patch file(s) remain in {self.work_dir}.")

        return commits_created

    def abort(self):
        """Abort the split-commit session and clean up."""
        if self.work_dir.exists():
            shutil.rmtree(self.work_dir)
            print(f"Cleaned up {self.work_dir}")

        if self.state_file.exists():
            self.state_file.unlink()
            print(f"Removed state file")

    def _generate_patch(self, output_file: Path):
        """Generate a patch from current working tree."""
        try:
            result = subprocess.run(
                ["git", "diff", "HEAD"],
                capture_output=True,
                text=True,
                check=True
            )
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(result.stdout)
        except subprocess.CalledProcessError as e:
            print(f"Error generating patch: {e}", file=sys.stderr)
            sys.exit(1)

    def _apply_patch(self, patch_file: Path):
        """Apply a patch file using git apply."""
        try:
            subprocess.run(
                ["git", "apply", str(patch_file)],
                check=True,
                capture_output=True,
                text=True
            )
        except subprocess.CalledProcessError as e:
            print(f"Error applying {patch_file}: {e.stderr}", file=sys.stderr)
            print("You may need to resolve conflicts manually.", file=sys.stderr)
            sys.exit(1)

    def _create_commit(self, message: Optional[str] = None):
        """Create a git commit."""
        # Stage all changes
        try:
            subprocess.run(["git", "add", "-u"], check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error staging changes: {e}", file=sys.stderr)
            sys.exit(1)

        # Commit with message or interactively
        if message:
            try:
                subprocess.run(
                    ["git", "commit", "-m", message],
                    check=True
                )
            except subprocess.CalledProcessError as e:
                print(f"Error creating commit: {e}", file=sys.stderr)
                sys.exit(1)
        else:
            try:
                subprocess.run(["git", "commit"], check=True)
            except subprocess.CalledProcessError as e:
                print(f"Error creating commit: {e}", file=sys.stderr)
                sys.exit(1)

    def _save_state(self, state: Dict):
        """Save session state."""
        state_dir = self.state_file.parent
        state_dir.mkdir(parents=True, exist_ok=True)

        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2)

    def _load_state(self) -> Optional[Dict]:
        """Load session state."""
        if not self.state_file.exists():
            return None

        with open(self.state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
