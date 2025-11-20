"""Tests for git_utils module."""

import pytest
import tempfile
from pathlib import Path
from git_split_commit.git_utils import hash_data, hash_file, sanitize_filename, unsanitize_filename


def test_hash_data_string():
    """Test hashing a string."""
    data = "Hello, World!\n"
    # This should match git's blob hash for this content
    result = hash_data(data)
    assert len(result) == 40  # SHA-1 is 40 hex characters
    assert result == "8ab686eafeb1f44702738c8b0f24f2567c36da6d"


def test_hash_data_bytes():
    """Test hashing bytes."""
    data = b"Hello, World!\n"
    result = hash_data(data)
    assert len(result) == 40
    assert result == "8ab686eafeb1f44702738c8b0f24f2567c36da6d"


def test_hash_file():
    """Test hashing a file."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
        f.write("Hello, World!\n")
        temp_path = f.name

    try:
        result = hash_file(temp_path)
        assert result == "8ab686eafeb1f44702738c8b0f24f2567c36da6d"
    finally:
        Path(temp_path).unlink()


def test_sanitize_filename():
    """Test sanitizing file paths to filenames."""
    assert sanitize_filename("a/foo/bar/baz.txt") == "foo::bar::baz.txt"
    assert sanitize_filename("b/lib/Module.pm") == "lib::Module.pm"
    assert sanitize_filename("simple.txt") == "simple.txt"


def test_unsanitize_filename():
    """Test unsanitizing filenames back to paths."""
    assert unsanitize_filename("foo::bar::baz.txt") == "foo/bar/baz.txt"
    assert unsanitize_filename("lib::Module.pm") == "lib/Module.pm"
    assert unsanitize_filename("simple.txt") == "simple.txt"


def test_sanitize_roundtrip():
    """Test that sanitize/unsanitize are inverses."""
    original = "a/foo/bar/baz.txt"
    sanitized = sanitize_filename(original)
    unsanitized = "a/" + unsanitize_filename(sanitized)
    assert original == unsanitized
