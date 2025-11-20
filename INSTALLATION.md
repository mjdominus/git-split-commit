# Installation Guide

## Python Version (Recommended)

The Python implementation is located in `src/git_split_commit/`.

### Prerequisites

- Python 3.12 or later
- Git

### Install from Source

```bash
cd /path/to/git-split-commit
pip install -e .
```

This installs `git-split-commit` as a command-line tool.

### Verify Installation

```bash
git split-commit --help
```

You should see the help message.

### Running Without Installation

If you don't want to install, you can run directly:

```bash
# Add src to PYTHONPATH
export PYTHONPATH=/path/to/git-split-commit/src:$PYTHONPATH

# Run as a module
python -m git_split_commit --help
```

## Development Setup

```bash
# Install in editable mode with development dependencies
pip install -e ".[dev]"

# Run tests
python manual_test.py
```

## Uninstall

```bash
pip uninstall git-split-commit
```

## Original Perl Version

The original Perl implementation is in `lib/` and `bin/`. It's kept for reference but the Python version is recommended for new users.
