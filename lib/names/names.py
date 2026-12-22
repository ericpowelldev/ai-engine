"""Checks of names: a name that builds a path, and the name of a launcher, `<brand>-<profile name>`; and the key made from a folder's path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import os
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Iterable, Optional

# CONSTANTS ---------------------------------------------------------------- #

PATH_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# The start of the folder name of a brand's own module, `agent-<brand>`.
BRAND_MODULE_PREFIX = "agent-"

# The count of hexadecimal digits of a path hash.
PATH_HASH_DIGITS = 12

# CORE - PATH AND LAUNCHER NAMES ---------------------------------------------------------------- #


def is_valid_path_name(name: str) -> bool:
    """Tell whether a name is lowercase letters and digits joined by single hyphens, so that it builds a safe path."""
    return isinstance(name, str) and PATH_NAME_PATTERN.match(name) is not None


def launcher_name(brand: str, profile_name: str) -> str:
    """Name the launcher of a profile for a brand: the brand, a hyphen, and the profile name."""
    return f"{brand}-{profile_name}"


def launcher_name_issue(brand: str, profile_name: str, exempt_folders: Iterable[Path] = ()) -> Optional[str]:
    """Return why a launcher cannot be named `<brand>-<profile name>`, or None when it can: a bad form of either part refuses it, and so does a program of the machine that it would shadow, unless that program lies in one of the exempt folders."""
    for label, part in (("brand", brand), ("profile name", profile_name)):
        if not is_valid_path_name(part):
            return f"the {label} {part!r} must be lowercase letters and digits joined by single hyphens"
    name = launcher_name(brand, profile_name)
    found = shutil.which(name)
    if found is None:
        return None
    if any(is_inside(found, folder) for folder in exempt_folders):
        return None
    return f"the launcher name {name!r} is already a program of this machine ({found}), so the launcher would never run"


# CORE - PATH KEYS ---------------------------------------------------------------- #


def real_path(path) -> str:
    """The path with `~` expanded, symlinks resolved, and case folded where the system folds it."""
    return os.path.normcase(os.path.realpath(os.path.expanduser(str(path))))


def is_inside(path, folder, *, same_counts: bool = True) -> bool:
    """Tell whether a path lies inside a folder once links are followed, and whether the folder itself counts when `same_counts` is true."""
    real, root = real_path(path), real_path(folder)
    return (same_counts and real == root) or real.startswith(root.rstrip(os.sep) + os.sep)


def stays_inside(relative: str) -> bool:
    """Tell whether a relative path names a place inside its folder: it is neither absolute nor leads up through `..`."""
    pure = PurePosixPath(relative.replace("\\", "/"))
    return not pure.is_absolute() and ".." not in pure.parts


def same_folder(first, second) -> bool:
    """Tell whether two paths name one folder, however each is reached."""
    return real_path(first) == real_path(second)


def module_file_path(module_key: str, file_name: str) -> str:
    """Give the path, in a wired folder, of a module's own file: the folder named for the module's key, and the file's name."""
    return f"{module_key}/{file_name}"


def path_hash(path) -> str:
    """The first digits of the SHA-256 of the real path, in hexadecimal."""
    return hashlib.sha256(real_path(path).encode("utf-8", "surrogateescape")).hexdigest()[:PATH_HASH_DIGITS]


def path_key(path) -> str:
    """The folder's final name in lowercase with every run of other characters as one hyphen, then a hyphen and the path hash."""
    words = re.sub(r"[^a-z0-9]+", "-", os.path.basename(real_path(path)).lower()).strip("-")
    return f"{words}-{path_hash(path)}" if words else path_hash(path)
