"""Problems in the routing fields of an entry: its `wiring` group and its file patterns."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional, Tuple

from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

BRACES = "{}"
FILETYPES_KEY = "filetypes"
# The field of an item or an entry that holds its `wiring` group.
WIRING_KEY = "wiring"
CURRENT_FOLDER_PREFIX = "./"

# The lists of a `wiring` group that route an entry. Every other key of the group is the group of keys for one brand.
ROUTING_LISTS = ("agent_roles", "agent_brands", "platforms")
# The routing lists of what only a main session runs, to which `agent_roles` does not apply.
SESSION_ROUTING_LISTS = ("agent_brands", "platforms")

# CORE - ROUTING CHECKS ---------------------------------------------------------------- #


def wiring_problem(wiring: Any, lists: Tuple[str, ...], other_lists: Tuple[str, ...] = ()) -> Optional[str]:
    """Return what is wrong with the form of a `wiring` group, or None. A key in `lists` holds a list of text, a key in `other_lists` does not apply here, and any other key is a group for one brand, named as a path name. Whether the items are known is for the caller to say."""
    if not isinstance(wiring, dict):
        return "wiring must be a group"
    for key, value in wiring.items():
        if key in other_lists and key not in lists:
            return f"wiring {key} does not apply here"
        if key in lists:
            if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                return f"wiring {key} must be a list of text"
        elif not is_valid_path_name(key):
            return f"wiring {key} is no brand's name: lowercase letters and digits joined by single hyphens"
        elif not isinstance(value, dict):
            return f"wiring {key} must be a group for one brand"
    return None


def brand_keys_of(wiring: dict) -> dict:
    """Give the groups of keys per brand of a `wiring` group: each key that is no routing list."""
    return {key: dict(group) for key, group in wiring.items() if key not in ROUTING_LISTS}


def count_limit(limits: Any, key: str) -> Optional[int]:
    """Return the value of a limit when it is a whole number that is not a bool, or None: such a limit means none."""
    value = limits.get(key) if isinstance(limits, Mapping) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def filetypes_problem(patterns: object) -> Optional[str]:
    """Return what is wrong with a list of file patterns, or None."""
    if not isinstance(patterns, list) or not all(isinstance(item, str) and item for item in patterns):
        return f"{FILETYPES_KEY} must be a list of text"
    for pattern in patterns:
        problem = filetype_problem(pattern)
        if problem:
            return problem
    return None


def filetype_problem(pattern: str) -> Optional[str]:
    """Return what is wrong with one file pattern, or None: a pattern that can never match."""
    if any(character in pattern for character in BRACES):
        return f"filetypes pattern {pattern} holds a brace, which no pattern reads: list each alternative as a pattern of its own"
    if pattern.startswith(CURRENT_FOLDER_PREFIX):
        return f"filetypes pattern {pattern} starts with {CURRENT_FOLDER_PREFIX}: write it relative to the project folder, without {CURRENT_FOLDER_PREFIX}"
    return None
