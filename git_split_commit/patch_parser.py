"""Parse git patch files into structured data.

This module provides classes to parse git patches (unified diff format)
and extract commit metadata, file changes, and individual hunks/chunks.
"""

from dataclasses import dataclass, field
from typing import List, Optional
import re


@dataclass
class PatchChunk:
    """Represents a single hunk/chunk of changes in a file."""

    # Chunk header info (e.g., @@ -25,6 +25,13 @@ sub new {)
    old_start: int  # Starting line in old file
    old_count: int  # Number of lines in old file
    new_start: int  # Starting line in new file
    new_count: int  # Number of lines in new file
    context: str = ""  # Text after @@ line (optional context)

    # The actual diff lines (including context, additions, deletions)
    lines: List[str] = field(default_factory=list)

    @property
    def header(self) -> str:
        """Generate the chunk header line."""
        result = f"@@ -{self.old_start},{self.old_count} +{self.new_start},{self.new_count} @@"
        if self.context:
            result += f" {self.context}"
        return result

    def to_patch_text(self, file_header: str) -> str:
        """Convert chunk to a standalone patch text that can be applied with git apply."""
        lines = [file_header, self.header] + self.lines
        # Ensure it ends with a newline
        if not lines[-1].endswith('\n'):
            lines[-1] += '\n'
        return '\n'.join(line.rstrip('\n') for line in lines) + '\n'


@dataclass
class PatchFile:
    """Represents changes to a single file in a patch."""

    old_path: str
    new_path: str
    old_sha: Optional[str] = None
    new_sha: Optional[str] = None
    old_mode: Optional[str] = None
    new_mode: Optional[str] = None

    chunks: List[PatchChunk] = field(default_factory=list)

    @property
    def path(self) -> str:
        """Return the primary file path (new path, or old if deleted)."""
        return self.new_path if self.new_path != "/dev/null" else self.old_path

    @property
    def header(self) -> str:
        """Generate the patch header for this file."""
        return f"--- {self.old_path}\n+++ {self.new_path}"

    def add_chunk(self, chunk: PatchChunk):
        """Add a chunk to this file."""
        self.chunks.append(chunk)


@dataclass
class Patch:
    """Represents a complete git patch with metadata and file changes."""

    commit_sha: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    subject: Optional[str] = None
    message: Optional[str] = None

    files: List[PatchFile] = field(default_factory=list)

    def add_file(self, patch_file: PatchFile):
        """Add a file to this patch."""
        self.files.append(patch_file)

    @property
    def all_chunks(self) -> List[tuple[PatchFile, PatchChunk]]:
        """Return all chunks across all files as (file, chunk) tuples."""
        result = []
        for pfile in self.files:
            for chunk in pfile.chunks:
                result.append((pfile, chunk))
        return result


class PatchParser:
    """Parser for git patch files."""

    # Regex patterns
    COMMIT_RE = re.compile(r'^commit\s+([0-9a-f]{40})')
    AUTHOR_RE = re.compile(r'^Author:\s+(.+)')
    DATE_RE = re.compile(r'^Date:\s+(.+)')
    DIFF_RE = re.compile(r'^diff --git a/(.+) b/(.+)')
    INDEX_RE = re.compile(r'^index\s+([0-9a-f]+)\.\.([0-9a-f]+)(?:\s+(\d+))?')
    OLD_FILE_RE = re.compile(r'^---\s+(.+)')
    NEW_FILE_RE = re.compile(r'^\+\+\+\s+(.+)')
    CHUNK_RE = re.compile(r'^@@\s+-(\d+)(?:,(\d+))?\s+\+(\d+)(?:,(\d+))?\s+@@(?:\s+(.*))?')

    def __init__(self, text: str):
        """Initialize parser with patch text."""
        self.lines = text.splitlines(keepends=True)
        self.pos = 0

    def current_line(self) -> Optional[str]:
        """Get current line without advancing."""
        if self.pos < len(self.lines):
            return self.lines[self.pos]
        return None

    def advance(self) -> Optional[str]:
        """Get current line and advance to next."""
        line = self.current_line()
        if line is not None:
            self.pos += 1
        return line

    def peek_matches(self, pattern: re.Pattern) -> bool:
        """Check if current line matches pattern without advancing."""
        line = self.current_line()
        return line is not None and pattern.match(line) is not None

    def parse(self) -> Patch:
        """Parse the patch file and return a Patch object."""
        patch = Patch()

        # Parse optional commit header
        self._parse_commit_header(patch)

        # Parse file diffs
        while self.current_line() is not None:
            if self.peek_matches(self.DIFF_RE):
                patch_file = self._parse_file()
                if patch_file:
                    patch.add_file(patch_file)
            else:
                self.advance()

        return patch

    def _parse_commit_header(self, patch: Patch):
        """Parse optional commit header (commit, author, date, message)."""
        # Look for commit line
        line = self.current_line()
        if line and (match := self.COMMIT_RE.match(line)):
            patch.commit_sha = match.group(1)
            self.advance()

            # Parse author and date
            line = self.current_line()
            if line and (match := self.AUTHOR_RE.match(line)):
                patch.author = match.group(1)
                self.advance()

            line = self.current_line()
            if line and (match := self.DATE_RE.match(line)):
                patch.date = match.group(1)
                self.advance()

            # Parse commit message (indented lines)
            message_lines = []
            while self.current_line():
                line = self.current_line()
                if line.startswith('    '):
                    message_lines.append(line[4:].rstrip())
                    self.advance()
                elif line.strip() == '':
                    self.advance()
                else:
                    break

            if message_lines:
                patch.subject = message_lines[0] if message_lines else None
                patch.message = '\n'.join(message_lines)

    def _parse_file(self) -> Optional[PatchFile]:
        """Parse a single file's changes."""
        # Parse diff --git line
        line = self.advance()
        if not line or not (match := self.DIFF_RE.match(line)):
            return None

        old_path = f"a/{match.group(1)}"
        new_path = f"b/{match.group(2)}"

        patch_file = PatchFile(old_path=old_path, new_path=new_path)

        # Parse optional index line
        line = self.current_line()
        if line and (match := self.INDEX_RE.match(line)):
            patch_file.old_sha = match.group(1)
            patch_file.new_sha = match.group(2)
            if match.group(3):
                patch_file.old_mode = match.group(3)
                patch_file.new_mode = match.group(3)
            self.advance()

        # Parse --- and +++ lines
        line = self.current_line()
        if line and (match := self.OLD_FILE_RE.match(line)):
            patch_file.old_path = match.group(1)
            self.advance()

        line = self.current_line()
        if line and (match := self.NEW_FILE_RE.match(line)):
            patch_file.new_path = match.group(1)
            self.advance()

        # Parse chunks
        while self.current_line() and self.peek_matches(self.CHUNK_RE):
            chunk = self._parse_chunk()
            if chunk:
                patch_file.add_chunk(chunk)

        return patch_file

    def _parse_chunk(self) -> Optional[PatchChunk]:
        """Parse a single chunk/hunk."""
        line = self.advance()
        if not line or not (match := self.CHUNK_RE.match(line)):
            return None

        old_start = int(match.group(1))
        old_count = int(match.group(2)) if match.group(2) else 1
        new_start = int(match.group(3))
        new_count = int(match.group(4)) if match.group(4) else 1
        context = match.group(5) or ""

        chunk = PatchChunk(
            old_start=old_start,
            old_count=old_count,
            new_start=new_start,
            new_count=new_count,
            context=context.rstrip(),
        )

        # Parse chunk lines (context, additions, deletions)
        # Stop at next chunk, next file, or end of input
        while self.current_line():
            line = self.current_line()

            # Stop conditions
            if (self.CHUNK_RE.match(line) or
                self.DIFF_RE.match(line) or
                line.startswith('diff ')):
                break

            # Diff lines start with ' ', '+', '-', or '\'
            if line and line[0] in (' ', '+', '-', '\\'):
                chunk.lines.append(line.rstrip('\n'))
                self.advance()
            else:
                # Empty line or end of chunk
                break

        return chunk


def parse_patch(text: str) -> Patch:
    """Parse a patch from text and return a Patch object.

    Args:
        text: The patch text to parse

    Returns:
        A Patch object containing the parsed data
    """
    parser = PatchParser(text)
    return parser.parse()


def parse_patch_file(filepath: str) -> Patch:
    """Parse a patch from a file and return a Patch object.

    Args:
        filepath: Path to the patch file

    Returns:
        A Patch object containing the parsed data
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()
    return parse_patch(text)
