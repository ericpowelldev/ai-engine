"""The settings changed outside the wiring: compares the settings file on disk by value with the copy of the settings it was last written from, and reports each difference that no `ignore` pattern of a settings document covers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import fnmatch
import json
from typing import Any, Iterable, List, Tuple

from lib.files.files import read_json_object, read_json_object_or_problem
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_path_claim
from lib.forms.settings_document import PATTERNS_KEY
from lib.options.settings_file import add_issue

from .settings_documents import loaded_documents
from .settings_file import SETTINGS_COPY_FILE, SETTINGS_FILE

# TYPES ---------------------------------------------------------------- #

Difference = Tuple[str, str]
"""A difference as its dotted path and its description. An item of a list differs at the path of the list."""

# HELPERS ---------------------------------------------------------------- #


def _show(value: Any) -> str:
    """Render a value as compact JSON, for a description."""
    return json.dumps(value, sort_keys=True)


def _same(first: Any, second: Any) -> bool:
    """Tell whether two values are equal by their JSON form, so that `1` and `true` differ."""
    return _show(first) == _show(second)


def _lacks(items: List[Any], item: Any) -> bool:
    """Tell whether a list has no item equal to the given one."""
    return not any(_same(item, other) for other in items)


def _list_differences(path: str, written: List[Any], current: List[Any]) -> List[Difference]:
    """Describe the items that a list lost and gained, comparing the lists as sets."""
    removed = [(path, f"the item {_show(item)} was removed from the list") for item in written if _lacks(current, item)]
    added = [(path, f"the item {_show(item)} was added to the list") for item in current if _lacks(written, item)]
    return removed + added


def _join(path: str, key: str) -> str:
    """Give the dotted path of a key under a path."""
    return f"{path}.{key}" if path else key


def _object_differences(path: str, written: dict, current: dict) -> List[Difference]:
    """Describe the differences of two objects key by key, in the order of the sorted keys."""
    found: List[Difference] = []
    for key in sorted(set(written) | set(current)):
        where = _join(path, key)
        if key not in current:
            found.append((where, f"the key was removed, it held {_show(written[key])}"))
        elif key not in written:
            found.append((where, f"the key was added, with {_show(current[key])}"))
        else:
            found += _value_differences(where, written[key], current[key])
    return found


def _value_differences(path: str, written: Any, current: Any) -> List[Difference]:
    """Describe the differences of two values: objects key by key, lists as sets, any other value as one change."""
    if isinstance(written, dict) and isinstance(current, dict):
        return _object_differences(path, written, current)
    if isinstance(written, list) and isinstance(current, list):
        return _list_differences(path, written, current)
    if _same(written, current):
        return []
    return [(path, f"the value changed from {_show(written)} to {_show(current)}")]


# CORE - SETTINGS COMPARISON ---------------------------------------------------------------- #


def differences(written: dict, current: dict) -> List[Difference]:
    """Give each difference between the settings that were written and the settings now on disk, as a dotted path and a description."""
    return _object_differences("", written, current)


def is_ignored(path: str, patterns: Iterable[str]) -> bool:
    """Tell whether a dotted path matches one of the patterns, where `*` stands for any text, dots included."""
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


# CORE - REPORT ---------------------------------------------------------------- #


def report_outside_changes(context) -> None:
    """Claim the settings file, so that no other report covers it, and report each setting of it that was changed since the last wiring wrote it. A settings file that the last wiring did not write is left alone."""
    log, folder = context.writer.previous_log, context.writer.wired_folder
    copy = folder / SETTINGS_COPY_FILE
    if log is None or SETTINGS_FILE not in log.file_paths() or not copy.is_file():
        return
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_path_claim(SETTINGS_FILE))
    current, problem = read_json_object_or_problem(folder / SETTINGS_FILE)
    if current is None:
        add_issue(context, f"the settings file {SETTINGS_FILE} was changed outside the wiring ({problem}), and the wiring writes it again")
        return
    patterns = [pattern for _source, document in loaded_documents(context) for group in document.ignore for pattern in group[PATTERNS_KEY]]
    for setting, text in differences(read_json_object(copy), current):
        if not is_ignored(setting, patterns):
            add_issue(context, f"the setting {setting} was changed outside the wiring ({text}), and the wiring writes the settings again")
