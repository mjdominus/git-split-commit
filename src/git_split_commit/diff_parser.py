"""Parse git diff output into individual hunks."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass
class Hunk:
    """Represents a single diff hunk."""

    file_path: str
    old_file: str  # "a/path/to/file"
    new_file: str  # "b/path/to/file"
    header_line: str  # "@@ -1,5 +3,7 @@ optional context"
    lines: list[str]  # The actual diff lines

    def to_patch(self) -> str:
        """Convert hunk back to a patch format."""
        patch_lines = [
            f"--- {self.old_file}",
            f"+++ {self.new_file}",
            self.header_line,
        ]
        patch_lines.extend(self.lines)
        return "\n".join(patch_lines) + "\n"

    def compute_hash(self) -> str:
        """Compute a hash of the hunk content for unique identification."""
        content = f"{self.file_path}:{self.header_line}:{''.join(self.lines)}"
        return hashlib.sha1(content.encode()).hexdigest()[:8]


def parse_diff(diff_text: str) -> Iterator[Hunk]:
    """Parse git diff output into individual hunks."""
    if not diff_text.strip():
        return

    lines = diff_text.split("\n")
    i = 0

    while i < len(lines):
        # Look for "diff --git" line
        if not lines[i].startswith("diff --git "):
            i += 1
            continue

        # Parse the diff header
        match = re.match(r"diff --git (a/\S+) (b/\S+)", lines[i])
        if not match:
            i += 1
            continue

        old_file = match.group(1)
        new_file = match.group(2)
        file_path = old_file[2:]  # Remove "a/" prefix

        i += 1

        # Skip lines until we find "---" (start of actual diff content)
        while i < len(lines) and not lines[i].startswith("---"):
            i += 1

        if i >= len(lines):
            break

        # Verify we have the --- and +++ lines
        if not lines[i].startswith("---"):
            continue

        minus_line = lines[i]
        i += 1

        if i >= len(lines) or not lines[i].startswith("+++"):
            continue

        plus_line = lines[i]
        i += 1

        # Now parse all hunks for this file
        while i < len(lines) and lines[i].startswith("@@"):
            # Parse hunk header
            header_line = lines[i]
            i += 1

            # Collect hunk lines (lines starting with ' ', '+', '-', or '\')
            hunk_lines = []
            while i < len(lines):
                line = lines[i]
                # Stop if we hit a new file or new hunk
                if line.startswith("diff --git ") or line.startswith("@@"):
                    break
                # Stop at end of meaningful content
                if line.startswith("---") or line.startswith("+++"):
                    # This might be the start of another file's diff
                    break

                # Include context, additions, deletions, and no-newline markers
                if line and line[0] in (' ', '+', '-', '\\'):
                    hunk_lines.append(line)
                    i += 1
                elif not line:  # Empty line
                    # Could be end of hunk or just whitespace
                    # For now, stop at empty lines
                    break
                else:
                    # Unknown line type, stop
                    break

            if hunk_lines:
                yield Hunk(
                    file_path=file_path,
                    old_file=old_file,
                    new_file=new_file,
                    header_line=header_line,
                    lines=hunk_lines,
                )


def write_hunk_to_file(hunk: Hunk, output_path: Path, sequence: int) -> Path:
    """Write a hunk to a file with a unique name."""
    # Create filename: path::hash-seqno
    # Replace / with :: in path to avoid directory creation
    safe_path = hunk.file_path.replace("/", "::")
    hunk_hash = hunk.compute_hash()
    filename = f"{safe_path}-{hunk_hash}-{sequence}"

    file_path = output_path / filename
    file_path.write_text(hunk.to_patch())

    return file_path


def split_diff_to_files(diff_text: str, output_dir: Path) -> list[Path]:
    """Split a diff into individual hunk files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    hunk_files = []
    file_sequences = {}  # Track sequence numbers per file

    for hunk in parse_diff(diff_text):
        # Get or initialize sequence for this file
        seq = file_sequences.get(hunk.file_path, 0) + 1
        file_sequences[hunk.file_path] = seq

        hunk_file = write_hunk_to_file(hunk, output_dir, seq)
        hunk_files.append(hunk_file)

    return hunk_files
