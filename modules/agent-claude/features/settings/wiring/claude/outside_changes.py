"""The settings changed outside the wiring: compares the settings file on disk by value with the settings it was last written from, which the wiring's log keeps, reports each difference that no `ignore` pattern of a settings document covers, and hands each one that a pattern covers, so that the settings file keeps it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import fnmatch
import json
from typing import Any, Iterable, List, Sequence, Tuple

from lib.files.files import read_json_object_or_problem
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_path_claim
from lib.forms.settings_document import PATTERNS_KEY
from lib.options.settings_file import add_issue

from .settings_documents import loaded_documents
from .settings_file import KEPT_CHANGES_HANDOFF, KEYS_KEY, SETTINGS_FILE, VALUE_KEY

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


def ignored_changes(written: dict, current: dict, patterns: Sequence[str], parents: Tuple[str, ...] = ()) -> List[dict]:
    """Give each changed setting whose dotted path matches a pattern, as its keys from the top and its value on disk, with no value for one that was removed. An ignored list or object is one setting."""
    found: List[dict] = []
    for key in sorted(set(written) | set(current)):
        keys = (*parents, key)
        if key in written and key in current and _same(written[key], current[key]):
            continue
        if is_ignored(".".join(keys), patterns):
            found.append({KEYS_KEY: list(keys), **({VALUE_KEY: current[key]} if key in current else {})})
        elif isinstance(written.get(key), dict) and isinstance(current.get(key), dict):
            found += ignored_changes(written[key], current[key], patterns, keys)
    return found


# CORE - REPORT ---------------------------------------------------------------- #


def report_outside_changes(context) -> None:
    """Claim the settings file, so that no other report covers it, report each setting of it that was changed since the last wiring wrote it, and hand the changes that an `ignore` pattern covers. A settings file that the last wiring did not write is left alone."""
    log = context.writer.previous_log
    written = None if log is None else log.value_of(SETTINGS_FILE)
    if not isinstance(written, dict):
        return
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_path_claim(SETTINGS_FILE))
    current, problem = read_json_object_or_problem(context.writer.wired_folder / SETTINGS_FILE)
    if current is None:
        add_issue(context, f"the settings file {SETTINGS_FILE} was changed outside the wiring ({problem}), and the wiring writes it again")
        return
    patterns = [pattern for _source, document in loaded_documents(context) for group in document.ignore for pattern in group[PATTERNS_KEY]]
    context.handoffs.hand(KEPT_CHANGES_HANDOFF, ignored_changes(written, current, patterns))
    for setting, text in differences(written, current):
        if not is_ignored(setting, patterns):
            add_issue(context, f"the setting {setting} was changed outside the wiring ({text}), and the wiring writes the settings again")
