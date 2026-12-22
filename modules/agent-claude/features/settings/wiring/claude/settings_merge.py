"""Merge the settings entries of Claude into one settings object: objects key by key, a later value wins, lists joined without repeats, and a list that an entry's `replace` names set whole. Each hook that an entry brings and a later entry removes is reported."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class SettingsEntry:
    """One settings entry: the source that names it in an issue, its settings, and the dotted paths of the lists it sets whole."""

    source: str
    settings: dict
    replace: Tuple[str, ...] = ()


@dataclass
class MergedSettings:
    """The merged settings, with each problem as a pair of a source and a message."""

    settings: dict = field(default_factory=dict)
    problems: List[Tuple[str, str]] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

DISABLE_HOOKS_KEY = "disableAllHooks"
HOOKS_KEY = "hooks"

# HELPERS ---------------------------------------------------------------- #


def merge_two(earlier: Any, later: Any) -> Any:
    """Merge a later value into an earlier one: objects key by key, lists joined without repeats, any other later value replaces."""
    if isinstance(earlier, dict) and isinstance(later, dict):
        merged = dict(earlier)
        for key, value in later.items():
            merged[key] = merge_two(merged[key], value) if key in merged else value
        return merged
    if isinstance(earlier, list) and isinstance(later, list):
        return earlier + [item for index, item in enumerate(later) if item not in earlier and item not in later[:index]]
    return later


def list_at(settings: Any, path: str) -> Optional[list]:
    """Give the list at a dotted path of nested objects, or None when the path does not lead to a list."""
    found = settings
    for part in path.split("."):
        if not isinstance(found, dict) or part not in found:
            return None
        found = found[part]
    return found if isinstance(found, list) else None


def set_path(settings: dict, path: str, value: Any) -> dict:
    """Give a copy of the settings with the value at a dotted path, creating the objects on the way. The input stays unchanged."""
    head, _, rest = path.partition(".")
    updated = dict(settings)
    if rest:
        child = settings.get(head)
        updated[head] = set_path(child if isinstance(child, dict) else {}, rest, value)
    else:
        updated[head] = value
    return updated


def hook_entries(settings: dict) -> List[Tuple[str, Any]]:
    """Give each hook entry of the settings as its event name and the entry, or nothing when `hooks` is no object of lists."""
    hooks = settings.get(HOOKS_KEY)
    if not isinstance(hooks, dict):
        return []
    return [(event, entry) for event, entries in hooks.items() if isinstance(entries, list) for entry in entries]


def removals(settings: dict, brought_hooks: List[Tuple[str, Any]]) -> List[str]:
    """Describe each brought hook entry that the settings lack, and `disableAllHooks` being true while a hook was brought."""
    present = hook_entries(settings)
    found = [f"the hook entry {json.dumps(entry, sort_keys=True)} of {event}, which a settings entry brings, is missing from the settings" for event, entry in brought_hooks if (event, entry) not in present]
    if brought_hooks and settings.get(DISABLE_HOOKS_KEY) is True:
        found.append(f"{DISABLE_HOOKS_KEY} is true, which turns off every hook that a settings entry brings")
    return found


def apply_entry(merged: dict, entry: SettingsEntry, problems: List[Tuple[str, str]]) -> dict:
    """Merge one entry onto the settings, then set each list that its `replace` names to the entry's own. A path that names no list of the entry is a problem."""
    merged = merge_two(merged, entry.settings)
    for path in entry.replace:
        replacement = list_at(entry.settings, path)
        if replacement is None:
            problems.append((entry.source, f"replace names {path}, which is no list in the settings of its entry, so it is left as merged"))
        else:
            merged = set_path(merged, path, replacement)
    return merged


# CORE - SETTINGS MERGE ---------------------------------------------------------------- #


def merge_entries(entries: Iterable[SettingsEntry]) -> MergedSettings:
    """Merge the entries in order onto an empty object. Each removal of a hook that an entry so far brought, as the merged settings show it at the end, is a problem of the entry that first caused it."""
    result = MergedSettings()
    brought: List[Tuple[str, Any]] = []
    removed: Dict[str, str] = {}
    for entry in entries:
        brought.extend(hook for hook in hook_entries(entry.settings) if hook not in brought)
        result.settings = apply_entry(result.settings, entry, result.problems)
        removed = {description: removed.get(description, entry.source) for description in removals(result.settings, brought)}
    result.problems.extend((source, description) for description, source in removed.items())
    return result
