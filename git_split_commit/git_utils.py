"""Git-related utility functions.

This module provides utilities for working with git, including
SHA-1 hashing functions compatible with git's blob format.
"""

import hashlib
from pathlib import Path
from typing import Union


def hash_data(data: Union[str, bytes]) -> str:
    """Compute SHA-1 hash of data using git's blob format.

    Git computes blob hashes as: sha1("blob <size>\\0<content>")

    Args:
        data: The data to hash (string or bytes)

    Returns:
        The SHA-1 hash as a 40-character hex string
    """
    if isinstance(data, str):
        data = data.encode('utf-8')

    # Git blob format: "blob <size>\0<content>"
    header = f"blob {len(data)}\0".encode('utf-8')
    full_data = header + data

    return hashlib.sha1(full_data).hexdigest()


def hash_file(filepath: Union[str, Path]) -> str:
    """Compute SHA-1 hash of a file using git's blob format.

    Args:
        filepath: Path to the file to hash

    Returns:
        The SHA-1 hash as a 40-character hex string
    """
    filepath = Path(filepath)

    with open(filepath, 'rb') as f:
        content = f.read()

    return hash_data(content)


def sanitize_filename(path: str) -> str:
    """Convert a file path to a safe filename for chunk files.

    Replaces forward slashes with double colons to make paths
    filesystem-safe while remaining readable.

    Args:
        path: The file path to sanitize

    Returns:
        Sanitized filename
    """
    # Remove leading a/ or b/ from git paths
    if path.startswith('a/') or path.startswith('b/'):
        path = path[2:]

    # Replace slashes with double colons
    return path.replace('/', '::')


def unsanitize_filename(filename: str) -> str:
    """Convert a sanitized filename back to a file path.

    Args:
        filename: The sanitized filename

    Returns:
        Original file path
    """
    return filename.replace('::', '/')
