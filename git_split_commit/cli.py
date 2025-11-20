"""Command-line interface for git-split-commit tools."""

import argparse
import sys
from pathlib import Path

from .patch_splitter import split_patch
from .commit_manager import CommitManager


def splitpatch_main():
    """Main entry point for git-splitpatch command."""
    parser = argparse.ArgumentParser(
        prog='git-splitpatch',
        description='Split a git patch file into individual chunk files',
    )
    parser.add_argument(
        'patch_file',
        help='Path to the patch file to split'
    )
    parser.add_argument(
        '-o', '--output-dir',
        default='.',
        help='Output directory for chunk files (default: current directory)'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output'
    )

    args = parser.parse_args()

    # Check if patch file exists
    patch_path = Path(args.patch_file)
    if not patch_path.exists():
        print(f"Error: Patch file not found: {args.patch_file}", file=sys.stderr)
        sys.exit(1)

    # Split the patch
    try:
        chunk_files = split_patch(args.patch_file, args.output_dir)

        if args.verbose:
            print(f"Split {args.patch_file} into {len(chunk_files)} chunks:")
            for chunk_file in chunk_files:
                print(f"  {chunk_file}")
        else:
            print(f"Created {len(chunk_files)} chunk files in {args.output_dir}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def split_commit_main():
    """Main entry point for git-split-commit command."""
    parser = argparse.ArgumentParser(
        prog='git-split-commit',
        description='Break a git commit into multiple smaller commits',
        epilog="""
Workflow:
  1. Run git-split-commit to split current changes into chunks
  2. Organize chunk files into subdirectories (one per commit)
  3. Optionally add a MESSAGE file in each subdirectory
  4. Run git-split-commit --commit to create commits
  5. Or run git-split-commit --abort to cancel
        """,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        '--directory',
        default='SPLIT',
        help='Working directory for split chunks (default: SPLIT)'
    )

    # Mutually exclusive actions
    action_group = parser.add_mutually_exclusive_group()
    action_group.add_argument(
        '--commit',
        action='store_true',
        help='Process organized chunks and create commits'
    )
    action_group.add_argument(
        '--abort',
        action='store_true',
        help='Abort the split-commit session and clean up'
    )

    parser.add_argument(
        'patch_file',
        nargs='?',
        help='Optional patch file to split (default: generate from working tree)'
    )

    args = parser.parse_args()

    manager = CommitManager(work_dir=Path(args.directory))

    try:
        if args.abort:
            # Abort session
            manager.abort()

        elif args.commit:
            # Process chunks and create commits
            commits = manager.commit()
            if commits == 0:
                sys.exit(1)

        else:
            # Initialize new session
            chunk_files = manager.init(args.patch_file)
            print(f"Split into {len(chunk_files)} chunks in {args.directory}/")
            print()
            print("Next steps:")
            print(f"  1. Organize chunk files in {args.directory}/ into subdirectories")
            print("     (one subdirectory per commit you want to create)")
            print("  2. Optionally add a MESSAGE file in each subdirectory")
            print(f"  3. Run: git-split-commit --commit")
            print()
            print("Or to cancel:")
            print(f"  git-split-commit --abort")

    except KeyboardInterrupt:
        print("\nInterrupted", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    # For development/testing
    split_commit_main()
