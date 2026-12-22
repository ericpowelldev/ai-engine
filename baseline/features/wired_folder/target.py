"""Resolve a path of a wired folder to its target: the parent folder is resolved and kept inside the folder, and the last name is never followed."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from baseline.file_names import WIRING_LOG_FILE_NAME

# TYPES ---------------------------------------------------------------- #


class OutsideWiredFolderError(ValueError):
    """A path leads outside the wired folder."""


# CONSTANTS ---------------------------------------------------------------- #

NOT_A_FILE_NAMES = ("", ".", "..")

# CORE - WRITE TARGETS ---------------------------------------------------------------- #


def resolve_target(root: Path, path: str) -> Path:
    """Return the target of a path under a resolved root: the resolved parent plus the name, which stays unresolved so that a link is the target itself."""
    text = str(path)
    if "\0" in text:
        raise ValueError(f"{text!r} holds a NUL byte")
    joined = root / text
    parent = joined.parent.resolve()
    name = joined.name
    inside = parent == root or root in parent.parents
    target = parent / name
    if name in NOT_A_FILE_NAMES or not inside or target == root / WIRING_LOG_FILE_NAME:
        raise OutsideWiredFolderError(f"{path!r} is not a file inside the wired folder")
    return target
