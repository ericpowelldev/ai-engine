"""Checks of names: a name that builds a path, the form of a variable's name, the name of a launcher, `<brand>-<profile name>`; the key made from a folder's path, and the names of modules."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import os
import re
import shutil
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Collection, Dict, Iterable, Mapping, Optional

try:
    import fcntl
except ImportError:  # Windows has no such module
    fcntl = None

# CONSTANTS ---------------------------------------------------------------- #

PATH_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

# The start of the folder name of a brand's own module, `agent-<brand>`.
BRAND_MODULE_PREFIX = "agent-"

# The start of the name of a module of the engine.
ENGINE_MODULE_PREFIX = "engine-"

# The form of a variable's name, and so of an env's: letters, digits, and underscores, not starting with a digit.
VARIABLE_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# The count of hexadecimal digits of a path hash.
PATH_HASH_DIGITS = 12

# The request of macOS for the path of an open file as the disk spells it, or None on a system without it.
SPELLING_REQUEST = getattr(fcntl, "F_GETPATH", None)
# The size of the buffer that the request fills, which is the longest path of macOS.
SPELLING_BUFFER_BYTES = 1024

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


def _folded(path: str) -> str:
    """Fold the case and the accents' form of a path, so that two spellings of one path are equal."""
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", path).casefold())


def _disk_spelling(path: str) -> Optional[str]:
    """Give an existing path as the disk spells it, or None when it cannot be opened or the system names another path, as it can for a file with several hard links."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except (OSError, ValueError):
        return None
    try:
        spelling = os.fsdecode(fcntl.fcntl(descriptor, SPELLING_REQUEST, b"\0" * SPELLING_BUFFER_BYTES).split(b"\0", 1)[0])
    except OSError:
        return None
    finally:
        os.close(descriptor)
    return spelling if spelling == path or _folded(spelling) == _folded(path) else None


def _as_on_disk(path: str) -> str:
    """Spell the longest part of an absolute path that the disk can name as the disk does, and keep the rest as it is. A system without the request keeps the whole path."""
    if SPELLING_REQUEST is None:
        return path
    known, rest = path, ""
    while True:
        spelling = _disk_spelling(known)
        if spelling is not None:
            return os.path.join(spelling, rest) if rest else spelling
        parent, name = os.path.split(known)
        if parent == known:
            return path
        known, rest = parent, os.path.join(name, rest) if rest else name


def real_path(path) -> str:
    """The path with `~` expanded, symlinks resolved, and one spelling for every case that the system reads as the same path: folded on Windows, and as the disk spells it on macOS."""
    return os.path.normcase(_as_on_disk(os.path.realpath(os.path.expanduser(str(path)))))


def is_inside(path, folder, *, same_counts: bool = True) -> bool:
    """Tell whether a path lies inside a folder once links are followed, and whether the folder itself counts when `same_counts` is true."""
    real, root = real_path(path), real_path(folder)
    return (same_counts and real == root) or real.startswith(root.rstrip(os.sep) + os.sep)


def relative_path(path, folder) -> str:
    """Give a path relative to a folder once links are followed, with `/` between its parts, or the whole path when it is on another drive."""
    real = os.path.realpath(path)
    try:
        return Path(os.path.relpath(real, os.path.realpath(folder))).as_posix()
    except ValueError:  # Windows has no relative path from one drive to another
        return Path(real).as_posix()


def stays_inside(relative: str) -> bool:
    """Tell whether a relative path names a place inside its folder: it is neither absolute nor leads up through `..`."""
    pure = PurePosixPath(relative.replace("\\", "/"))
    return not pure.is_absolute() and ".." not in pure.parts and not os.path.splitdrive(relative)[0]


def same_folder(first, second) -> bool:
    """Tell whether two paths name one folder, however each is reached."""
    return real_path(first) == real_path(second)


def path_hash(path) -> str:
    """The first digits of the SHA-256 of the real path, in hexadecimal."""
    return hashlib.sha256(real_path(path).encode("utf-8", "surrogateescape")).hexdigest()[:PATH_HASH_DIGITS]


def path_words(path) -> str:
    """The folder's final name in lowercase with every run of other characters as one hyphen, which is empty when it has no letter or digit of ASCII."""
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(real_path(path)).lower()).strip("-")


def path_key(path) -> str:
    """The words of the folder's final name, then a hyphen and the path hash, or the hash alone."""
    words = path_words(path)
    return f"{words}-{path_hash(path)}" if words else path_hash(path)


def module_names(module_folders: Mapping[str, object], engine_keys: Collection[str] = ()) -> Dict[str, str]:
    """Give each module, by its key, its name: `engine-` and the words of its folder's name for a module of the engine's, which always stands, and for another the words, or its whole key when it has none or shares its name with another module."""
    words = {key: path_words(folder) for key, folder in module_folders.items()}
    names = {key: f"{ENGINE_MODULE_PREFIX}{name}" if key in engine_keys else name for key, name in words.items()}
    counts = Counter(names.values())
    return {key: name if key in engine_keys or (name and counts[name] == 1) else key for key, name in names.items()}
