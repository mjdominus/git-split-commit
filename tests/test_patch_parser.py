"""Tests for patch_parser module."""

import pytest
from git_split_commit.patch_parser import parse_patch, PatchChunk


def test_parse_simple_patch():
    """Test parsing a simple patch with one file and one chunk."""
    patch_text = """commit b9648f3e0f3f6fbddb9332e6dfcc5b6c57d8bf33
Author: Test User <test@example.com>
Date:   Fri May 14 17:39:43 2010 -0400

    Test commit message

diff --git a/test.txt b/test.txt
index 1234567..abcdefg 100644
--- a/test.txt
+++ b/test.txt
@@ -1,3 +1,4 @@
 line 1
 line 2
+line 3
 line 4
"""

    patch = parse_patch(patch_text)

    # Check commit metadata
    assert patch.commit_sha == "b9648f3e0f3f6fbddb9332e6dfcc5b6c57d8bf33"
    assert patch.author == "Test User <test@example.com>"
    assert patch.subject == "Test commit message"

    # Check files
    assert len(patch.files) == 1
    file = patch.files[0]
    assert file.old_path == "a/test.txt"
    assert file.new_path == "b/test.txt"

    # Check chunks
    assert len(file.chunks) == 1
    chunk = file.chunks[0]
    assert chunk.old_start == 1
    assert chunk.old_count == 3
    assert chunk.new_start == 1
    assert chunk.new_count == 4


def test_parse_multiple_files():
    """Test parsing a patch with multiple files."""
    patch_text = """diff --git a/file1.txt b/file1.txt
--- a/file1.txt
+++ b/file1.txt
@@ -1,1 +1,2 @@
 old line
+new line

diff --git a/file2.txt b/file2.txt
--- a/file2.txt
+++ b/file2.txt
@@ -1,1 +1,1 @@
-removed
+added
"""

    patch = parse_patch(patch_text)
    assert len(patch.files) == 2
    assert patch.files[0].path == "b/file1.txt"
    assert patch.files[1].path == "b/file2.txt"


def test_chunk_header_generation():
    """Test that chunk headers are generated correctly."""
    chunk = PatchChunk(
        old_start=25,
        old_count=6,
        new_start=25,
        new_count=13,
        context="sub new {",
        lines=[" sub form { $_[0]{f} }"]
    )

    assert chunk.header == "@@ -25,6 +25,13 @@ sub new {"


def test_parse_patch_without_commit():
    """Test parsing a patch without commit header (index diff)."""
    patch_text = """diff --git a/test.txt b/test.txt
index 1234567..abcdefg 100644
--- a/test.txt
+++ b/test.txt
@@ -1,1 +1,2 @@
 existing line
+new line
"""

    patch = parse_patch(patch_text)
    assert patch.commit_sha is None
    assert patch.author is None
    assert len(patch.files) == 1
