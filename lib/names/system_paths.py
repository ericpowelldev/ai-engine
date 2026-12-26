"""The paths and links that Windows writes in ways of its own, each brought to one form that is the same on every system: a drive as Git Bash names it, the spellings of one path, and a junction."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import stat

# CONSTANTS ---------------------------------------------------------------- #

GIT_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?:/|$)")

# CORE - SYSTEM PATHS ---------------------------------------------------------------- #


def native_path(path: str) -> str:
    """Give a path with the drive that Git Bash names as a folder of the root, `/d/work`, written as Windows does, `D:/work`, and any other path as it is."""
    return GIT_BASH_DRIVE.sub(lambda found: f"{found.group(1).upper()}:/", path, count=1) if os.name == "nt" else path


def one_spelling(path: str) -> str:
    """Give one text for the ways that Windows writes one absolute path, with `/` between its parts and a capital drive, and the path as it is elsewhere."""
    if os.name != "nt":
        return path
    drive, rest = os.path.splitdrive(native_path(path))
    return drive.upper().replace("\\", "/") + rest.replace("\\", "/")


def same_path(first: str, second: str) -> bool:
    """Tell whether two absolute paths are the same text, without regard to case on Windows."""
    return os.path.normcase(first) == os.path.normcase(second)


def is_link(path) -> bool:
    """Tell whether a path is a link: a symbolic link, or a junction of Windows, a folder that leads to another one just the same."""
    if os.path.islink(path):
        return True
    try:
        return os.name == "nt" and os.lstat(path).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    except OSError:
        return False
