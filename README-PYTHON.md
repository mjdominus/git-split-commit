# git-split-commit (Python Implementation)

Break a git commit into multiple smaller commits interactively.

## Overview

`git-split-commit` helps you reorganize changes into logical commits. Instead of using multiple `git add -p` passes, you can:

1. Extract all changes into individual "hunk" files
2. Organize hunks into subdirectories (one per commit you want to create)
3. Let git-split-commit create commits from the organized hunks

## Installation

```bash
pip install -e .
```

This installs the `git-split-commit` command, making it available as a git subcommand.

## Quick Start

```bash
# 1. Start a split-commit session from a base commit
git split-commit --from HEAD~3

# 2. Organize the hunk files in SPLIT/ into subdirectories
# Move related hunks into subdirectories like:
#   SPLIT/01-feature-x/
#   SPLIT/02-bugfix-y/
#   SPLIT/03-refactor/

# 3. Optionally create .message files for commit messages
echo "Add feature X" > SPLIT/01-feature-x/.message

# 4. Create the commits
git split-commit --commit
```

## Workflow Details

### Starting a Session

```bash
git split-commit --from BASE_COMMIT
```

This command:
- Creates a new branch at `BASE_COMMIT`
- Extracts the diff between `BASE_COMMIT` and `HEAD`
- Splits the diff into individual hunk files in `SPLIT/` directory
- Saves session state

Options:
- `--from BASE`: Required. The base commit to split from
- `--directory DIR`: Working directory for hunks (default: `SPLIT`)
- `--branch NAME`: Branch name to create (default: `split-commit-TIMESTAMP`)

### Organizing Hunks

After starting a session, examine the files in `SPLIT/`:

```bash
$ ls SPLIT/
file1.txt::abc12345-1  file1.txt::abc12345-2  file2.txt::def67890-1
```

Each file represents one hunk from your changes. Organize them into commits:

```bash
# Create subdirectories for each commit you want
mkdir SPLIT/01-add-feature
mkdir SPLIT/02-fix-bug

# Move related hunks into each directory
mv SPLIT/file1.txt::*-1 SPLIT/01-add-feature/
mv SPLIT/file1.txt::*-2 SPLIT/02-fix-bug/
mv SPLIT/file2.txt::* SPLIT/01-add-feature/

# Optionally create commit messages
echo "Add new feature X" > SPLIT/01-add-feature/.message
echo "Fix bug in validation" > SPLIT/02-fix-bug/.message
```

Tips:
- Use numeric prefixes (01-, 02-, etc.) to control commit order
- Subdirectories are processed alphabetically
- If no `.message` file exists, git will open your editor for the commit message

### Creating Commits

```bash
git split-commit --commit
```

This command:
- Processes each subdirectory in alphabetical order
- Applies hunks from each subdirectory
- Creates a commit (using `.message` file if present)
- Cleans up the `SPLIT/` directory and session state

### Aborting a Session

```bash
git split-commit --abort
```

This command:
- Returns to your original branch/commit
- Deletes the split-commit branch
- Removes the `SPLIT/` directory
- Clears session state

## Examples

### Splitting Recent Work

You made several changes and want to split them into focused commits:

```bash
# Start from your last good commit
git split-commit --from HEAD~1

# Organize hunks (use your preferred method)
# Then commit
git split-commit --commit
```

### Splitting Multiple Commits

You have 3 messy commits that should be 5 focused commits:

```bash
# Start from before the messy commits
git split-commit --from HEAD~3

# All changes from those 3 commits are now split into hunks
# Organize into 5 logical commits
# Then commit
git split-commit --commit
```

### Custom Directory and Branch

```bash
git split-commit --from main --directory HUNKS --branch feature/reorganize

# Work in HUNKS/ directory
# On branch feature/reorganize
```

## Design Decisions

### Why hunks in files?

- Easy to inspect with standard tools (`cat`, `less`, your editor)
- Easy to organize with standard tools (`mv`, `mkdir`)
- Easy to version control if needed
- Works with any file manager or shell

### Why subdirectories?

- Natural grouping mechanism
- Clear visual organization
- Alphabetical ordering is predictable
- Can use numeric prefixes to control order

### Why separate --from and --commit?

- Separates the "extract" phase from the "commit" phase
- Allows iterative organization without re-extracting
- Clear session state management

## Limitations

- Hunks left in the base directory (not in subdirectories) are an error
  - You must either commit them or delete them
- Conflicts during patch application abort the entire --commit operation
  - This should only happen if you edit hunk files
- Currently only supports `--from BASE` (not arbitrary commit lists)

## Development

Run tests:

```bash
python manual_test.py
```

The test suite creates temporary git repositories and tests the full workflow.

## Comparison to git add -p

Traditional workflow:
1. Run `git add -p`
2. Interactively select hunks for commit A
3. Commit
4. Repeat for commit B, C, etc.

With git-split-commit:
1. Extract all hunks to files (once)
2. Organize files into commits (visually, with normal tools)
3. Create all commits (automatically)

Benefits:
- See all changes at once
- Use familiar file operations
- Easier to reorganize if you change your mind
- Can take breaks and resume later

## License

MIT
