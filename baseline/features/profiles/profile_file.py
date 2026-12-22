"""Read one `profile.json`: the profile's name, description, and the profile it extends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from baseline.file_names import PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.features.issues.issues import Issues
from lib.files.files import read_json_object_or_problem
from lib.names.names import real_path

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ProfileFile:
    """One `profile.json` as read: where it is, and its parts with the missing ones filled."""

    folder: str
    name: str
    description: str = ""
    extends: Optional[str] = None


# CONSTANTS ---------------------------------------------------------------- #

# The start of the one path form that starts at the engine's own folder, as in `engine:modules/usage`.
ENGINE_PATH_PREFIX = "engine:"

# HELPERS ---------------------------------------------------------------- #


def resolve_path(text: str, base_folder: str, home_folder: str, engine_root: str) -> str:
    """Resolve a stated path to an absolute one: after `engine:` from the engine's folder, from the home folder for `~`, as it is when absolute, else from the base folder. Symlinks stay as they are."""
    if text.startswith(ENGINE_PATH_PREFIX):
        return os.path.abspath(os.path.join(engine_root, text[len(ENGINE_PATH_PREFIX):].lstrip("/\\")))
    if text == "~" or text.startswith(("~/", "~\\")):
        text = os.path.join(home_folder, text[2:])
    return os.path.abspath(os.path.join(base_folder, text))


def _relative_inside(folder: str, root: str) -> Optional[str]:
    """Give the path of a folder relative to a root when the folder is the root or lies inside it, else None."""
    if folder != root and not folder.startswith(root.rstrip(os.sep) + os.sep):
        return None
    return os.path.relpath(folder, root)


def path_text(folder: str, base_folder: str, engine_root: str) -> str:
    """Write a folder's path as a profile states it, with `/`: `engine:` and the path from the engine's folder when the folder lies inside it, as written or once symlinks are resolved; else the path relative to the base folder, or the absolute path when no relative path joins them."""
    for inside, root in ((os.path.abspath(folder), os.path.abspath(engine_root)), (real_path(folder), real_path(engine_root))):
        relative = _relative_inside(inside, root)
        if relative is not None:
            return ENGINE_PATH_PREFIX + Path(relative).as_posix()
    try:
        return Path(os.path.relpath(os.path.abspath(folder), os.path.abspath(base_folder))).as_posix()
    except ValueError:
        return Path(os.path.abspath(folder)).as_posix()


def default_profile_name(folder: str) -> str:
    """Name a profile for its folder, or for the folder that holds a `.profile` folder."""
    folder = os.path.abspath(folder)
    if os.path.basename(folder) == PROJECT_PROFILE_FOLDER_NAME:
        folder = os.path.dirname(folder)
    return os.path.basename(folder)


def _text_part(data: dict, key: str, source: str, issues: Issues) -> str:
    """Read a part that must be text: empty when it is missing or not text."""
    value = data.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        issues.add(source, f"{key} is not text, so it is ignored")
        return ""
    return value


# CORE - PROFILE FILE READING ---------------------------------------------------------------- #


def read_profile_file(folder: str, home_folder: str, engine_root: str, issues: Issues) -> Optional[ProfileFile]:
    """Read the `profile.json` of a folder, or give None with an issue when it is missing or unusable."""
    folder = os.path.abspath(folder)
    path = os.path.join(folder, PROFILE_FILE_NAME)
    if not os.path.isfile(path):
        issues.add(path, f"{PROFILE_FILE_NAME} is missing, so the folder is not a profile")
        return None
    data, problem = read_json_object_or_problem(Path(path))
    if data is None:
        issues.add(path, problem)
        return None
    name = _text_part(data, "name", path, issues).strip() or default_profile_name(folder)
    extends_text = _text_part(data, "extends", path, issues).strip()
    return ProfileFile(
        folder=folder,
        name=name,
        description=_text_part(data, "description", path, issues),
        extends=resolve_path(extends_text, folder, home_folder, engine_root) if extends_text else None,
    )
