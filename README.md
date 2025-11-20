git-split-commit
================

Break a git commit into multiple smaller commits

The idea here is that you have a bunch of changes and you want to turn
the various changes into commits.  Some of the changes should go into
one commit, some into another, perhaps some other changes into a
third.  A few additional changes are not ready for committing and
should stay in the working tree for further work.

One way to do this is to make some `git-add -p` passes until one
commit-worth of changes have been staged in the index, then commit the
index, and repeat.  This is the workflow I described in my blog
article [my git habits](http://blog.plover.com/prog/git-habits.html).

This project, `git-split-commit`, provides an alternative, one I hope
is more convenient.

`git-split-commit` will take the current set of diffs, break it into
chunks, and write each chunk into a file in a special directory.  You
will create some subdirectories and sort the chunks into the
subdirectories.  When you run `git-split-commit` again, it will
examine the subdirectories and turn each one into a commit that
includes the changes given by just the chunk files in that directory.
If a directory contains a file called `MESSAGE`, that file will be
used as the log message for the commit; otherwise you will be prompted
as usual.

To discard a change, delete its patch file.  To leave a change
uncommitted in the working tree, leave its patch file alone.

## Installation

This project is written in Python 3.12+. To install:

```bash
pip install -e .
```

Or use directly with PYTHONPATH:

```bash
export PYTHONPATH=/path/to/git-split-commit:$PYTHONPATH
```

## Usage

### Basic Workflow

1. **Split your changes into chunks:**
   ```bash
   git-split-commit
   ```
   This creates a `SPLIT/` directory with individual chunk files for each hunk in your working tree.

2. **Organize chunks into commits:**
   ```bash
   cd SPLIT/
   mkdir commit1 commit2 commit3
   mv some-file-1 some-file-2 commit1/
   mv other-file-1 commit2/
   # ... organize remaining chunks ...
   ```

3. **Optionally add commit messages:**
   ```bash
   echo "Fix bug in authentication" > commit1/MESSAGE
   echo "Add new feature" > commit2/MESSAGE
   ```

4. **Create the commits:**
   ```bash
   git-split-commit --commit
   ```

5. **Or abort if you change your mind:**
   ```bash
   git-split-commit --abort
   ```

### Splitting Existing Patch Files

You can also split an existing patch file:

```bash
git-splitpatch path/to/patch.diff -o output_directory/
```

### Advanced Options

- Use a custom working directory:
  ```bash
  git-split-commit --directory MY_SPLIT_DIR
  ```

- Split a specific patch file instead of working tree:
  ```bash
  git-split-commit path/to/patch.diff
  ```

## Project Structure

- `git_split_commit/` - Main Python package
  - `patch_parser.py` - Parse git patches into structured data
  - `patch_splitter.py` - Split patches into individual chunk files
  - `git_utils.py` - Git utilities (hashing, path sanitization)
  - `commit_manager.py` - Manage the split-commit workflow
  - `cli.py` - Command-line interfaces

- `tests/` - Test suite (pytest)
- `t.dat/` - Test data from original Perl implementation

For further thoughts and notes, see [the NOTES file in the
repository](https://github.com/mjdominus/git-split-commit/blob/master/NOTES).
