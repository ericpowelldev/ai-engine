"""Merge settings entries into one settings object: objects key by key, a later value wins, lists joined without repeats, and a list that an entry's `replace` names set whole."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Iterable, Optional, Sequence, Tuple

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


# CORE - SETTINGS MERGE ---------------------------------------------------------------- #


def merge_entries(entries: Iterable[Tuple[dict, Sequence[str]]]) -> dict:
    """Merge each entry, as its settings and the dotted paths it sets whole, in order onto an empty object. A path that names no list of its entry leaves the merged list."""
    merged: dict = {}
    for settings, replace in entries:
        merged = merge_two(merged, settings)
        for path in replace:
            replacement = list_at(settings, path)
            if replacement is not None:
                merged = set_path(merged, path, replacement)
    return merged
