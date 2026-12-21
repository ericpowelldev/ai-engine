"""Problems in the routing fields of an entry: its `wiring` group and its file patterns."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional, Tuple

# CONSTANTS ---------------------------------------------------------------- #

BRACES = "{}"
CURRENT_FOLDER_PREFIX = "./"

# CORE - ROUTING CHECKS ---------------------------------------------------------------- #


def wiring_problem(wiring: Any, lists: Tuple[str, ...], other_lists: Tuple[str, ...] = ()) -> Optional[str]:
    """Return what is wrong with the form of a `wiring` group, or None. A key in `lists` holds a list of text, a key in `other_lists` does not apply here, and any other key is a group for one brand. Whether the items are known is for the caller to say."""
    if not isinstance(wiring, dict):
        return "wiring must be a group"
    for key, value in wiring.items():
        if key in other_lists and key not in lists:
            return f"wiring {key} does not apply here"
        if key in lists:
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                return f"wiring {key} must be a list of text"
        elif not isinstance(value, dict):
            return f"wiring {key} must be a group for one brand"
    return None


def filetype_problem(pattern: str) -> Optional[str]:
    """Return what is wrong with one file pattern, or None: a pattern that can never match."""
    if any(character in pattern for character in BRACES):
        return f"filetypes pattern {pattern} holds a brace, which no pattern reads: list each alternative as a pattern of its own"
    if pattern.startswith(CURRENT_FOLDER_PREFIX):
        return f"filetypes pattern {pattern} starts with {CURRENT_FOLDER_PREFIX}: write it relative to the project folder, without {CURRENT_FOLDER_PREFIX}"
    return None
