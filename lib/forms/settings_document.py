"""The form of an agent settings document, `wiring/<brand>/settings.json` of a module: its `enforce` and `ignore` groups, and the reading of one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, List, Optional

from lib.forms.handed import is_text

# TYPES ---------------------------------------------------------------- #


@dataclass
class SettingsDocument:
    """The valid groups of one agent settings document, with one problem for each group or list that is left out."""

    enforce: List[dict] = field(default_factory=list)
    ignore: List[dict] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

ENFORCE_KEY = "enforce"
IGNORE_KEY = "ignore"
# The key of an `enforce` group that holds its settings, and the key of an `ignore` group that holds its patterns.
SETTINGS_KEY = "settings"
PATTERNS_KEY = "patterns"
DOCUMENT_FILE_NAME = f"{SETTINGS_KEY}.json"

# HELPERS ---------------------------------------------------------------- #


def _is_path(value: Any) -> bool:
    """Tell whether a value is a dotted path: a text whose parts between the dots all have something in them."""
    return is_text(value) and all(part.strip() for part in value.split("."))


def _enforce_problem(group: Any) -> Optional[str]:
    """Return the first thing wrong with one `enforce` group, or None."""
    if not isinstance(group, dict):
        return "a group must be an object"
    if not is_text(group.get("why")):
        return "why must be a text with something in it"
    if not isinstance(group.get(SETTINGS_KEY), dict):
        return f"{SETTINGS_KEY} must be an object"
    replace = group.get("replace", [])
    if not isinstance(replace, list) or not all(_is_path(item) for item in replace):
        return "replace must be a list of dotted paths"
    return None


def _ignore_problem(group: Any) -> Optional[str]:
    """Return the first thing wrong with one `ignore` group, or None."""
    if not isinstance(group, dict):
        return "a group must be an object"
    if not is_text(group.get("why")):
        return "why must be a text with something in it"
    patterns = group.get(PATTERNS_KEY)
    if not isinstance(patterns, list) or not patterns or not all(is_text(item) for item in patterns):
        return f"{PATTERNS_KEY} must be a list of text with at least one item"
    return None


def _valid_groups(document: dict, key: str, find_problem: Callable[[Any], Optional[str]], problems: List[str]) -> List[dict]:
    """Return the valid groups under a key, adding one problem for each group that is left out or for a key that is not a list."""
    groups = document.get(key, [])
    if not isinstance(groups, list):
        problems.append(f"{key} must be a list")
        return []
    valid = []
    for position, group in enumerate(groups, start=1):
        found = find_problem(group)
        if found:
            problems.append(f"{key} group at position {position}: {found}")
        else:
            valid.append(group)
    return valid


# CORE - SETTINGS DOCUMENT ---------------------------------------------------------------- #


def document_path(module_folder: str, wiring_folder: str, brand: str) -> Path:
    """Give the path of a module's agent settings document for a brand: the document file in the module's wiring folder of that brand."""
    return Path(module_folder) / wiring_folder / brand / DOCUMENT_FILE_NAME


def read_settings_document(path: Path) -> Optional[SettingsDocument]:
    """Read an agent settings document, or give None when there is no file. A file that cannot be read or holds no object is one problem with no group."""
    if not path.is_file():
        return None
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return SettingsDocument(problems=[f"cannot read: {error}"])
    if not isinstance(document, dict):
        return SettingsDocument(problems=["the document must be an object"])
    problems: List[str] = []
    enforce = _valid_groups(document, ENFORCE_KEY, _enforce_problem, problems)
    ignore = _valid_groups(document, IGNORE_KEY, _ignore_problem, problems)
    return SettingsDocument(
        enforce=[{"why": group["why"], SETTINGS_KEY: group[SETTINGS_KEY], "replace": list(group.get("replace", []))} for group in enforce],
        ignore=[{"why": group["why"], PATTERNS_KEY: list(group[PATTERNS_KEY])} for group in ignore],
        problems=problems,
    )
