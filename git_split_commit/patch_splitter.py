"""Split git patches into individual chunk files.

This module provides functionality to split a patch file containing
multiple file changes and hunks into separate, individual chunk files
that can be organized and applied independently.
"""

from pathlib import Path
from typing import List, Union

from .patch_parser import parse_patch_file, Patch
from .git_utils import sanitize_filename


def split_patch(
    patch_file: Union[str, Path],
    output_dir: Union[str, Path] = ".",
) -> List[str]:
    """Split a patch file into individual chunk files.

    Each chunk (hunk) in the patch is written to a separate file with
    a name like: filename-seqno

    Args:
        patch_file: Path to the patch file to split
        output_dir: Directory to write chunk files to (default: current dir)

    Returns:
        List of created chunk file paths
    """
    patch_file = Path(patch_file)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Parse the patch
    patch = parse_patch_file(str(patch_file))

    # Track chunk files per file path (for numbering)
    file_counters = {}
    created_files = []

    # Process each file and its chunks
    for patch_file_obj in patch.files:
        # Get the primary path and sanitize it
        path = patch_file_obj.path
        safe_path = sanitize_filename(path)

        # Initialize counter for this file
        if safe_path not in file_counters:
            file_counters[safe_path] = 1

        # Write each chunk to a separate file
        for chunk in patch_file_obj.chunks:
            chunk_num = file_counters[safe_path]
            chunk_filename = f"{safe_path}-{chunk_num}"
            chunk_path = output_dir / chunk_filename

            # Generate the patch text for this chunk
            patch_text = chunk.to_patch_text(patch_file_obj.header)

            # Write the chunk file
            with open(chunk_path, 'w', encoding='utf-8') as f:
                f.write(patch_text)

            created_files.append(str(chunk_path))
            file_counters[safe_path] += 1

    return created_files


def split_patch_to_dir(
    patch_file: Union[str, Path],
    output_dir: Union[str, Path],
) -> List[str]:
    """Split a patch file into a specific directory.

    This is a convenience wrapper around split_patch that ensures
    the output directory is created.

    Args:
        patch_file: Path to the patch file to split
        output_dir: Directory to write chunk files to

    Returns:
        List of created chunk file paths
    """
    return split_patch(patch_file, output_dir)
