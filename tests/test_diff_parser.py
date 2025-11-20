"""Tests for diff_parser module."""

import tempfile
from pathlib import Path

from git_split_commit.diff_parser import Hunk, parse_diff, split_diff_to_files


def test_parse_simple_diff():
    """Test parsing a simple diff with one hunk."""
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
"""
    hunks = list(parse_diff(diff))
    assert len(hunks) == 1

    hunk = hunks[0]
    assert hunk.file_path == "file.txt"
    assert hunk.old_file == "a/file.txt"
    assert hunk.new_file == "b/file.txt"
    assert hunk.header_line == "@@ -1,3 +1,4 @@"
    assert len(hunk.lines) == 4


def test_parse_diff_multiple_files():
    """Test parsing a diff with multiple files."""
    diff = """\
diff --git a/file1.txt b/file1.txt
index abc123..def456 100644
--- a/file1.txt
+++ b/file1.txt
@@ -1,2 +1,3 @@
 line 1
+added to file1
 line 2
diff --git a/file2.txt b/file2.txt
index 111222..333444 100644
--- a/file2.txt
+++ b/file2.txt
@@ -1,2 +1,3 @@
 line 1
+added to file2
 line 2
"""
    hunks = list(parse_diff(diff))
    assert len(hunks) == 2
    assert hunks[0].file_path == "file1.txt"
    assert hunks[1].file_path == "file2.txt"


def test_parse_diff_multiple_hunks_same_file():
    """Test parsing a diff with multiple hunks in the same file."""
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
@@ -10,3 +11,4 @@
 line 10
+another added line
 line 11
 line 12
"""
    hunks = list(parse_diff(diff))
    assert len(hunks) == 2
    assert hunks[0].file_path == "file.txt"
    assert hunks[1].file_path == "file.txt"
    assert hunks[0].header_line == "@@ -1,3 +1,4 @@"
    assert hunks[1].header_line == "@@ -10,3 +11,4 @@"


def test_hunk_to_patch():
    """Test converting a hunk back to patch format."""
    hunk = Hunk(
        file_path="test.txt",
        old_file="a/test.txt",
        new_file="b/test.txt",
        header_line="@@ -1,2 +1,3 @@",
        lines=[" line 1", "+added", " line 2"],
    )

    patch = hunk.to_patch()
    expected = """\
--- a/test.txt
+++ b/test.txt
@@ -1,2 +1,3 @@
 line 1
+added
 line 2
"""
    assert patch == expected


def test_split_diff_to_files():
    """Test splitting a diff into files."""
    diff = """\
diff --git a/file.txt b/file.txt
index abc123..def456 100644
--- a/file.txt
+++ b/file.txt
@@ -1,2 +1,3 @@
 line 1
+added
 line 2
@@ -5,2 +6,3 @@
 line 5
+another
 line 6
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / "hunks"
        files = split_diff_to_files(diff, output_dir)

        assert len(files) == 2
        assert all(f.exists() for f in files)

        # Check filenames follow the pattern
        assert all("file.txt" in f.name for f in files)
        assert any("-1" in f.name for f in files)
        assert any("-2" in f.name for f in files)

        # Verify content
        for f in files:
            content = f.read_text()
            assert content.startswith("--- a/file.txt\n")
            assert "+++ b/file.txt\n" in content
            assert "@@ -" in content


def test_parse_empty_diff():
    """Test parsing an empty diff."""
    hunks = list(parse_diff(""))
    assert len(hunks) == 0


def test_parse_diff_with_deletions():
    """Test parsing a diff with deleted lines."""
    diff = """\
diff --git a/file.txt b/file.txt
index abc123..def456 100644
--- a/file.txt
+++ b/file.txt
@@ -1,4 +1,2 @@
 line 1
-deleted line
-another deleted
 line 2
"""
    hunks = list(parse_diff(diff))
    assert len(hunks) == 1
    assert "-deleted line" in hunks[0].lines
    assert "-another deleted" in hunks[0].lines


def test_hunk_compute_hash():
    """Test that hunk hashes are consistent and unique."""
    hunk1 = Hunk(
        file_path="test.txt",
        old_file="a/test.txt",
        new_file="b/test.txt",
        header_line="@@ -1,2 +1,3 @@",
        lines=[" line 1", "+added", " line 2"],
    )

    hunk2 = Hunk(
        file_path="test.txt",
        old_file="a/test.txt",
        new_file="b/test.txt",
        header_line="@@ -1,2 +1,3 @@",
        lines=[" line 1", "+added", " line 2"],
    )

    hunk3 = Hunk(
        file_path="test.txt",
        old_file="a/test.txt",
        new_file="b/test.txt",
        header_line="@@ -5,2 +6,3 @@",
        lines=[" line 5", "+different", " line 6"],
    )

    # Same hunks should have same hash
    assert hunk1.compute_hash() == hunk2.compute_hash()

    # Different hunks should have different hashes
    assert hunk1.compute_hash() != hunk3.compute_hash()
