"""git-split-commit: Break a git commit into multiple smaller commits."""

__version__ = "0.1.0"
__author__ = "Mark Dominus"

from .patch_parser import Patch, PatchFile, PatchChunk
from .patch_splitter import split_patch
from .git_utils import hash_data, hash_file

__all__ = [
    "Patch",
    "PatchFile",
    "PatchChunk",
    "split_patch",
    "hash_data",
    "hash_file",
]
