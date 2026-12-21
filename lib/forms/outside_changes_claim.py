"""The form of a claim of a place against outside changes: one path, or one pattern, relative to the wired folder, whose changes made from outside are left to the module that claims them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from fnmatch import fnmatchcase
from pathlib import PurePosixPath
from typing import Any, Optional

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

OUTSIDE_CHANGES_CLAIM = "outside_changes_claim"
PATH_KEY = "path"
PATTERN_KEY = "pattern"

# HELPERS ---------------------------------------------------------------- #


def _stays_inside(relative: str) -> bool:
    """Tell whether a relative place stays inside its folder: it is neither absolute nor leads up through `..`."""
    pure = PurePosixPath(relative.replace("\\", "/"))
    return not pure.is_absolute() and ".." not in pure.parts


# CORE - OUTSIDE CHANGES CLAIMS ---------------------------------------------------------------- #


def build_path_claim(path: str) -> dict:
    """Build a claim of one file, by its path relative to the wired folder."""
    return {PATH_KEY: path}


def build_pattern_claim(pattern: str) -> dict:
    """Build a claim of the files whose paths relative to the wired folder match a pattern, where `*` also matches across folders."""
    return {PATTERN_KEY: pattern}


def outside_changes_claim_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a claim against outside changes, or None. A claim has a path or a pattern, never both, and stays inside the wired folder."""
    if not isinstance(value, dict):
        return "the value is not an object"
    keys = [key for key in (PATH_KEY, PATTERN_KEY) if key in value]
    if len(keys) != 1:
        return "the value has not exactly one of a path and a pattern"
    place = value[keys[0]]
    if not is_text(place):
        return f"the value's {keys[0]} is not a text"
    return None if _stays_inside(place) else f"the value's {keys[0]} leaves the wired folder"


def claim_covers(claim: dict, relative_path: str) -> bool:
    """Tell whether a claim covers a file, by its path relative to the wired folder written with `/`."""
    wanted = PurePosixPath(relative_path.replace("\\", "/")).as_posix()
    if PATH_KEY in claim:
        return PurePosixPath(claim[PATH_KEY]).as_posix() == wanted
    return fnmatchcase(wanted, claim[PATTERN_KEY])
