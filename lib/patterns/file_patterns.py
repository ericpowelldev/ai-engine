"""File patterns: the expression that tells whether a relative path with forward slashes matches a pattern, and the relative path of a file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import sys
from typing import List, Pattern, Tuple

# CONSTANTS ---------------------------------------------------------------- #

ANY_FOLDERS = "**/"
ANY_TEXT = "**"
SPECIAL_CHARACTERS = "\\.[]{}()*+?^$|"

# The folder that macOS names both `/tmp` and `/private/tmp`, among others.
PRIVATE_PREFIX = "/private"

# Whether file paths match without regard to case, as on the file systems of macOS and Windows.
PATHS_IGNORE_CASE = sys.platform in ("darwin", "win32")

# HELPERS ---------------------------------------------------------------- #


def _comparable(path: str, separator: str) -> str:
    """Give a path with `/` between its parts and without a leading `/private`, so that every way to write one folder compares alike."""
    path = path.replace(separator, "/")
    if path == PRIVATE_PREFIX or path.startswith(PRIVATE_PREFIX + "/"):
        return path[len(PRIVATE_PREFIX) :]
    return path


def _pattern_token(pattern: str, index: int) -> Tuple[str, int]:
    """Give the expression of the pattern's token at an index, and the length of that token."""
    if pattern.startswith(ANY_FOLDERS, index):
        return "(.*/)?", len(ANY_FOLDERS)
    if pattern.startswith(ANY_TEXT, index):
        return ".*", len(ANY_TEXT)
    character = pattern[index]
    if character == "*":
        return "[^/]*", 1
    if character == "?":
        return "[^/]", 1
    return ("\\" + character if character in SPECIAL_CHARACTERS else character), 1


# CORE - PATTERNS ---------------------------------------------------------------- #


def pattern_expression(pattern: str, ignore_case: bool = False) -> Pattern:
    """Build the expression of a file pattern, anchored at both ends: `**/` is any folders or none, `**` any text, `*` any text but a slash, `?` one character but a slash, and every other character itself, without regard to case when asked."""
    parts: List[str] = []
    index = 0
    while index < len(pattern):
        expression, length = _pattern_token(pattern, index)
        parts.append(expression)
        index += length
    return re.compile("^" + "".join(parts) + "$", re.IGNORECASE if ignore_case else 0)


def relative_path(file: str, folder: str, ignore_case: bool = PATHS_IGNORE_CASE, separator: str = os.sep) -> str:
    """Give a file's path relative to a folder, with `/` between its parts, else the path without its leading slashes. Both names of a private folder compare alike, and the folder names match without regard to case when asked."""
    path = _comparable(file, separator)
    base = _comparable(folder, separator).rstrip("/")
    compared_path, compared_base = (path.lower(), base.lower()) if ignore_case else (path, base)
    if base and compared_path.startswith(compared_base + "/"):
        return path[len(base) + 1 :]
    return path.lstrip("/")
