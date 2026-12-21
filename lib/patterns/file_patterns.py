"""File patterns: the expression that tells whether a relative path with forward slashes matches a pattern."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import List, Pattern, Tuple

# CONSTANTS ---------------------------------------------------------------- #

ANY_FOLDERS = "**/"
ANY_TEXT = "**"
SPECIAL_CHARACTERS = "\\.[]{}()*+?^$|"

# HELPERS ---------------------------------------------------------------- #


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
