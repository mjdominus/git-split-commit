"""Tests for patch_splitter module."""

import pytest
import tempfile
from pathlib import Path
from git_split_commit.patch_splitter import split_patch


def test_split_simple_patch():
    """Test splitting a simple patch."""
    patch_text = """diff --git a/test.txt b/test.txt
--- a/test.txt
+++ b/test.txt
@@ -1,3 +1,4 @@
 line 1
 line 2
+line 3
 line 4
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)

        # Create patch file
        patch_file = tmpdir / "test.patch"
        patch_file.write_text(patch_text)

        # Split it
        output_dir = tmpdir / "output"
        chunk_files = split_patch(patch_file, output_dir)

        # Should create 1 chunk file
        assert len(chunk_files) == 1
        assert "test.txt-1" in chunk_files[0]

        # Verify chunk content
        chunk_path = Path(chunk_files[0])
        assert chunk_path.exists()
        content = chunk_path.read_text()
        assert "--- a/test.txt" in content
        assert "+++ b/test.txt" in content
        assert "@@ -1,3 +1,4 @@" in content


def test_split_multiple_files():
    """Test splitting a patch with multiple files."""
    patch_text = """diff --git a/file1.txt b/file1.txt
--- a/file1.txt
+++ b/file1.txt
@@ -1,1 +1,2 @@
 old
+new

diff --git a/file2.txt b/file2.txt
--- a/file2.txt
+++ b/file2.txt
@@ -1,1 +1,1 @@
-removed
+added
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        patch_file = tmpdir / "test.patch"
        patch_file.write_text(patch_text)

        output_dir = tmpdir / "output"
        chunk_files = split_patch(patch_file, output_dir)

        # Should create 2 chunk files
        assert len(chunk_files) == 2
        assert any("file1.txt-1" in f for f in chunk_files)
        assert any("file2.txt-1" in f for f in chunk_files)


def test_split_multiple_chunks_same_file():
    """Test splitting a file with multiple chunks."""
    patch_text = """diff --git a/test.txt b/test.txt
--- a/test.txt
+++ b/test.txt
@@ -1,2 +1,3 @@
 line 1
+line 1.5
 line 2
@@ -10,2 +11,3 @@
 line 10
+line 10.5
 line 11
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        patch_file = tmpdir / "test.patch"
        patch_file.write_text(patch_text)

        output_dir = tmpdir / "output"
        chunk_files = split_patch(patch_file, output_dir)

        # Should create 2 chunk files for same file
        assert len(chunk_files) == 2
        assert any("test.txt-1" in f for f in chunk_files)
        assert any("test.txt-2" in f for f in chunk_files)


def test_sanitized_paths():
    """Test that paths are sanitized in chunk filenames."""
    patch_text = """diff --git a/lib/foo/bar.py b/lib/foo/bar.py
--- a/lib/foo/bar.py
+++ b/lib/foo/bar.py
@@ -1,1 +1,2 @@
 old
+new
"""

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        patch_file = tmpdir / "test.patch"
        patch_file.write_text(patch_text)

        output_dir = tmpdir / "output"
        chunk_files = split_patch(patch_file, output_dir)

        # Should sanitize the path (/ becomes ::)
        assert len(chunk_files) == 1
        assert "lib::foo::bar.py-1" in chunk_files[0]
