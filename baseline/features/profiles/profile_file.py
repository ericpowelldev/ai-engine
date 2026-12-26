"""Read one `profile.json` as it states its parts, with no name resolved and no env filled, and write a profile's parts in their order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from baseline.features.issues.issues import Issues
from baseline.file_names import (
    PROFILE_CONFIGURATION_KEY,
    PROFILE_DESCRIPTION_KEY,
    PROFILE_EXTENDS_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LIMITS_KEY,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    PROFILE_NAME_KEY,
    PROJECT_PROFILE_FOLDER_NAME,
)
from lib.files.files import read_json_object_or_problem
from lib.names.names import real_path
from lib.names.system_paths import native_path

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ProfileFile:
    """One `profile.json` as read: where it is, and its parts as stated, with the missing ones filled. `extends` is None when the profile states none. Once the texts are filled, `stated_texts` holds them as stated."""

    folder: str
    name: str
    description: str = ""
    extends: Optional[str] = None
    modules: Dict[str, Any] = field(default_factory=dict)
    load_order: List[Any] = field(default_factory=list)
    limits: Dict[str, Any] = field(default_factory=dict)
    configuration: Dict[str, Any] = field(default_factory=dict)
    stated_texts: Dict[str, str] = field(default_factory=dict)

    @property
    def file(self) -> str:
        """Give the path of the `profile.json`."""
        return os.path.join(self.folder, PROFILE_FILE_NAME)


# CONSTANTS ---------------------------------------------------------------- #

# The start of the one path form that starts at the engine's own folder, as in `engine:modules/usage`.
ENGINE_PATH_PREFIX = "engine:"

# The parts of a profile file, in the order a profile states them.
PROFILE_FIELDS = (
    PROFILE_NAME_KEY,
    PROFILE_DESCRIPTION_KEY,
    PROFILE_EXTENDS_KEY,
    PROFILE_MODULES_KEY,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_LIMITS_KEY,
    PROFILE_CONFIGURATION_KEY,
)

# HELPERS ---------------------------------------------------------------- #


def resolve_path(text: str, base_folder: str, home_folder: str, engine_root: str) -> str:
    """Resolve a stated path to an absolute one: after `engine:` from the engine's folder, from the home folder for `~`, as it is when absolute, else from the base folder. Symlinks stay as they are."""
    if text.startswith(ENGINE_PATH_PREFIX):
        return os.path.abspath(os.path.join(engine_root, text[len(ENGINE_PATH_PREFIX):].lstrip("/\\")))
    if text == "~" or text.startswith(("~/", "~\\")):
        text = os.path.join(home_folder, text[2:])
    return os.path.abspath(os.path.join(base_folder, native_path(text)))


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


def _typed_part(data: dict, key: str, wanted: type, described: str, source: str, issues: Issues) -> Any:
    """Read a part that must be of one type: an empty one when it is missing, or not of that type (the last is reported)."""
    value = data.get(key)
    if value is None:
        return wanted()
    if not isinstance(value, wanted):
        issues.add(source, f"{key} is not {described}, so it is ignored")
        return wanted()
    return value


# CORE - PROFILE FILE ---------------------------------------------------------------- #


def in_profile_order(data: dict) -> dict:
    """Give the parts of a profile file in the order a profile states them, with any other field last."""
    known = [key for key in PROFILE_FIELDS if key in data]
    return {key: data[key] for key in [*known, *(key for key in data if key not in known)]}


def read_profile_file(folder: str, issues: Issues) -> Optional[ProfileFile]:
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
    for key in data:
        if key not in PROFILE_FIELDS:
            issues.add(path, f"{key} is not a field of a profile, so it is ignored")
    return ProfileFile(
        folder=folder,
        name=_typed_part(data, PROFILE_NAME_KEY, str, "text", path, issues).strip() or default_profile_name(folder),
        description=_typed_part(data, PROFILE_DESCRIPTION_KEY, str, "text", path, issues),
        extends=_typed_part(data, PROFILE_EXTENDS_KEY, str, "text", path, issues).strip() or None,
        modules=_typed_part(data, PROFILE_MODULES_KEY, dict, "an object", path, issues),
        load_order=_typed_part(data, PROFILE_LOAD_ORDER_KEY, list, "a list", path, issues),
        limits=_typed_part(data, PROFILE_LIMITS_KEY, dict, "an object", path, issues),
        configuration=_typed_part(data, PROFILE_CONFIGURATION_KEY, dict, "an object", path, issues),
    )
