"""The form of an agent settings document, `content/settings/<brand>.json` of a module: its `enforce` and `ignore` groups, and the reading of one."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, List, Optional

from lib.files.files import read_json_object_or_problem
from lib.forms.handed import is_text

# TYPES ---------------------------------------------------------------- #


@dataclass
class SettingsDocument:
    """The valid groups of one settings document, with one problem for each group or list that is left out."""

    enforce: List[dict] = field(default_factory=list)
    ignore: List[dict] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

DOCUMENT_PATH = "content/settings/{brand}.json"
ENFORCE_KEY = "enforce"
IGNORE_KEY = "ignore"
# The key of an `enforce` group that holds its settings, the key that names the paths they replace, and the key of an `ignore` group that holds its patterns.
SETTINGS_KEY = "settings"
REPLACE_KEY = "replace"
PATTERNS_KEY = "patterns"

# HELPERS ---------------------------------------------------------------- #


def _is_path(value: Any) -> bool:
    """Tell whether a value is a dotted path: a text whose parts between the dots all have something in them."""
    return is_text(value) and all(part.strip() for part in value.split("."))


def _enforce_problem(group: dict) -> Optional[str]:
    """Return the first thing wrong with the fields of one `enforce` group besides its why, or None."""
    if not isinstance(group.get(SETTINGS_KEY), dict):
        return f"{SETTINGS_KEY} must be an object"
    replace = group.get(REPLACE_KEY, [])
    if not isinstance(replace, list) or not all(_is_path(item) for item in replace):
        return f"{REPLACE_KEY} must be a list of dotted paths"
    return None


def _ignore_problem(group: dict) -> Optional[str]:
    """Return what is wrong with the patterns of one `ignore` group, or None."""
    patterns = group.get(PATTERNS_KEY)
    if not isinstance(patterns, list) or not patterns or not all(is_text(item) for item in patterns):
        return f"{PATTERNS_KEY} must be a list of text with at least one item"
    return None


def _valid_groups(document: dict, key: str, fields_problem: Callable[[dict], Optional[str]], problems: List[str]) -> List[dict]:
    """Give the valid groups under a key, adding one problem for each group that is left out or for a key that is no list."""
    groups = document.get(key, [])
    if not isinstance(groups, list):
        problems.append(f"{key} must be a list")
        return []
    valid = []
    for position, group in enumerate(groups, start=1):
        if not isinstance(group, dict):
            problem = "a group must be an object"
        elif not is_text(group.get("why")):
            problem = "why must be a text with something in it"
        else:
            problem = fields_problem(group)
        if problem:
            problems.append(f"{key} group at position {position}: {problem}")
        else:
            valid.append(group)
    return valid


# CORE - SETTINGS DOCUMENT ---------------------------------------------------------------- #


def read_settings_document(path: Path) -> SettingsDocument:
    """Read a settings document. A missing file has no group, and one that cannot be read or holds no object is one problem."""
    if not path.is_file():
        return SettingsDocument()
    data, problem = read_json_object_or_problem(path)
    if data is None:
        return SettingsDocument(problems=[problem])
    problems: List[str] = []
    enforce = _valid_groups(data, ENFORCE_KEY, _enforce_problem, problems)
    return SettingsDocument(enforce, _valid_groups(data, IGNORE_KEY, _ignore_problem, problems), problems)
