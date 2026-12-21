"""Read one `profile.json`: the profile's name, description, brands, and the profile it extends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Optional

from baseline.file_names import PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.issues.issues import Issues
from lib.files.files import NotAnObjectError, read_json_object

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ProfileFile:
    """One `profile.json` as read: where it is, and its parts with the missing ones filled."""

    folder: str
    name: str
    description: str = ""
    brands: List[str] = field(default_factory=list)
    extends: Optional[str] = None


# HELPERS ---------------------------------------------------------------- #


def resolve_path(text: str, base_folder: str, home_folder: str) -> str:
    """Resolve a stated path to an absolute one: from the home folder for `~`, as it is when absolute, else from the base folder. Symlinks stay as they are."""
    if text == "~" or text.startswith(("~/", "~\\")):
        text = os.path.join(home_folder, text[2:])
    return os.path.abspath(os.path.join(base_folder, text))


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


def _brands_part(data: dict, source: str, issues: Issues) -> List[str]:
    """Read `brands`: its non-empty texts without repeats, in order. Anything else is reported and left out."""
    value = data.get("brands")
    if value is None:
        return []
    if not isinstance(value, list):
        issues.add(source, "brands is not a list, so the profile has no brand")
        return []
    brands: List[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            issues.add(source, f"the brand {item!r} is not a name, so it is ignored")
        elif item not in brands:
            brands.append(item)
    return brands


# CORE - PROFILE FILE READING ---------------------------------------------------------------- #


def read_profile_file(folder: str, home_folder: str, issues: Issues) -> Optional[ProfileFile]:
    """Read the `profile.json` of a folder, or give None with an issue when it is missing or unusable."""
    folder = os.path.abspath(folder)
    path = os.path.join(folder, PROFILE_FILE_NAME)
    if not os.path.isfile(path):
        issues.add(path, f"{PROFILE_FILE_NAME} is missing, so the folder is not a profile")
        return None
    try:
        data = read_json_object(path)
    except NotAnObjectError:
        issues.add(path, f"{PROFILE_FILE_NAME} does not hold an object")
        return None
    except (OSError, ValueError) as error:
        issues.add(path, f"cannot read {PROFILE_FILE_NAME}: {error}")
        return None
    name = _text_part(data, "name", path, issues).strip() or default_profile_name(folder)
    extends_text = _text_part(data, "extends", path, issues).strip()
    return ProfileFile(
        folder=folder,
        name=name,
        description=_text_part(data, "description", path, issues),
        brands=_brands_part(data, path, issues),
        extends=resolve_path(extends_text, folder, home_folder) if extends_text else None,
    )
