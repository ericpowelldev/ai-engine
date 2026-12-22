"""Read a load order file and lay its list over an inherited one by the folder each entry's path reaches, keeping the file each field of an entry comes from."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from baseline.file_names import LOAD_ORDER_MODULES_KEY, MODULE_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.profiles.profile_file import resolve_path
from lib.files.files import read_json_object_or_problem
from lib.names.names import real_path

# TYPES ---------------------------------------------------------------- #


@dataclass
class LoadOrderEntry:
    """One module of a resolved load order: its folder, whether it loads, the options that each file lays over it in order, the file that each field comes from, and whether it is the baseline, which is always first and on."""

    path: str
    enabled: bool = True
    option_layers: List[Tuple[str, dict]] = field(default_factory=list)
    sources: Dict[str, str] = field(default_factory=dict)
    is_baseline: bool = False


@dataclass(frozen=True)
class Placement:
    """Where an entry asks to go: the side, the target's path as written, and the target's path resolved."""

    side: str
    stated: str
    path: str


@dataclass(frozen=True)
class RawEntry:
    """One entry as a file states it: its path as written and resolved, and each other field, None when the file lacks it (False for `remove`)."""

    stated: str
    path: str
    enabled: Optional[bool] = None
    options: Optional[dict] = None
    placement: Optional[Placement] = None
    remove: bool = False


@dataclass(frozen=True)
class LoadOrderFile:
    """One load order file as read: its entries, whether they lay over the inherited list, and where it is."""

    file: str
    entries: List[RawEntry] = field(default_factory=list)
    inherit: bool = True


# CONSTANTS ---------------------------------------------------------------- #

FIELD_PATH = "path"
FIELD_ENABLED = "enabled"
FIELD_OPTIONS = "options"
FIELD_AFTER = "after"
FIELD_BEFORE = "before"
FIELD_REMOVE = "remove"

# The key under which an entry's sources name the file that set its position.
FIELD_PLACE = "place"

# The fields of a load order entry, in the order a file states them.
ENTRY_FIELDS = (FIELD_PATH, FIELD_ENABLED, FIELD_OPTIONS, FIELD_AFTER, FIELD_BEFORE, FIELD_REMOVE)

# HELPERS ---------------------------------------------------------------- #


def _optional_text(item: dict, key: str, label: str, file: str, issues: Issues) -> Optional[str]:
    """Read a field that must be text: None when it is missing, empty, or not text (the last is reported)."""
    value = item.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        issues.add(file, f"{label}: {key} is not text, so it is ignored")
        return None
    return value.strip() or None


def _optional_flag(item: dict, key: str, label: str, file: str, issues: Issues) -> Optional[bool]:
    """Read a field that must be true or false: None when it is missing or not a flag (the last is reported)."""
    value = item.get(key)
    if value is None:
        return None
    if not isinstance(value, bool):
        issues.add(file, f"{label}: {key} is not true or false, so it is ignored")
        return None
    return value


def _optional_object(item: dict, key: str, label: str, file: str, issues: Issues) -> Optional[dict]:
    """Read a field that must be an object: None when it is missing or not an object (the last is reported)."""
    value = item.get(key)
    if value is None:
        return None
    if not isinstance(value, dict):
        issues.add(file, f"{label}: {key} is not an object, so it is ignored")
        return None
    return value


def _stated_path(item: dict, file: str, issues: Issues) -> Optional[str]:
    """Read an entry's `path` as written, or give None with an issue when it is missing, empty, or not text."""
    value = item.get(FIELD_PATH)
    if not isinstance(value, str) or not value.strip():
        issues.add(file, "an entry has no path, so it is skipped")
        return None
    return value.strip()


def _placement(item: dict, stated: str, file: str, home_folder: str, engine_root: str, issues: Issues) -> Optional[Placement]:
    """Read `after` or `before` and resolve its path from the file's folder. `after` wins when both are stated, with an issue."""
    after = _optional_text(item, FIELD_AFTER, stated, file, issues)
    before = _optional_text(item, FIELD_BEFORE, stated, file, issues)
    if after and before:
        issues.add(file, f"{stated}: both after and before are stated, so before is ignored")
    side, target = (FIELD_AFTER, after) if after else (FIELD_BEFORE, before)
    if target is None:
        return None
    return Placement(side, target, resolve_path(target, os.path.dirname(file), home_folder, engine_root))


def _raw_entry(item: object, file: str, home_folder: str, engine_root: str, issues: Issues) -> Optional[RawEntry]:
    """Read one entry of a file, or give None with an issue when it is not an object or has no path."""
    if not isinstance(item, dict):
        issues.add(file, "an entry is not an object, so it is skipped")
        return None
    stated = _stated_path(item, file, issues)
    if stated is None:
        return None
    return RawEntry(
        stated=stated,
        path=resolve_path(stated, os.path.dirname(file), home_folder, engine_root),
        enabled=_optional_flag(item, FIELD_ENABLED, stated, file, issues),
        options=_optional_object(item, FIELD_OPTIONS, stated, file, issues),
        placement=_placement(item, stated, file, home_folder, engine_root, issues),
        remove=bool(_optional_flag(item, FIELD_REMOVE, stated, file, issues)),
    )


def has_module(path: str) -> bool:
    """Tell whether a folder holds a `module.json`."""
    return os.path.isfile(os.path.join(path, MODULE_FILE_NAME))


def _index_of(entries: List[LoadOrderEntry], path: str) -> Optional[int]:
    """Find the position of the entry whose folder a path reaches, however each path reaches it."""
    real = real_path(path)
    for position, entry in enumerate(entries):
        if real_path(entry.path) == real:
            return position
    return None


def _copy_entry(entry: LoadOrderEntry) -> LoadOrderEntry:
    """Copy an entry, so that laying over the copy leaves the original as it is."""
    return dataclasses.replace(entry, option_layers=list(entry.option_layers), sources=dict(entry.sources))


def _place(entries: List[LoadOrderEntry], entry: LoadOrderEntry, raw: RawEntry, file: str, issues: Issues) -> None:
    """Put an entry beside the target of its placement, or at the end when it has none, names itself, or names a folder the list lacks. An entry already listed leaves its old place first."""
    old = _index_of(entries, entry.path)
    if old is not None:
        del entries[old]
    placement = raw.placement
    if placement is not None:
        if real_path(placement.path) == real_path(entry.path):
            issues.add(file, f"{raw.stated}: {placement.side} names the entry itself, so it goes to the end")
        else:
            position = _index_of(entries, placement.path)
            if position is not None and entries[position].is_baseline and placement.side == FIELD_BEFORE:
                issues.add(file, f"{raw.stated}: {placement.side} names the baseline, which is always first, so it goes right after it")
                entries.insert(position + 1, entry)
                return
            if position is not None:
                entries.insert(position + 1 if placement.side == FIELD_AFTER else position, entry)
                return
            issues.add(file, f"{raw.stated}: {placement.side} names {placement.stated}, which the list lacks, so it goes to the end")
    entries.append(entry)


def _introduce(entries: List[LoadOrderEntry], raw: RawEntry, file: str, issues: Issues) -> None:
    """Add a module that the list lacks, beside its target or at the end, or skip it with an issue when its folder holds no `module.json`."""
    if not has_module(raw.path):
        issues.add(file, f"{raw.stated}: {raw.path} holds no {MODULE_FILE_NAME}, so it is skipped")
        return
    entry = LoadOrderEntry(
        path=raw.path,
        enabled=True if raw.enabled is None else raw.enabled,
        option_layers=[(file, raw.options)] if raw.options is not None else [],
        sources={key: file for key in (FIELD_PATH, FIELD_ENABLED, FIELD_PLACE)},
    )
    _place(entries, entry, raw, file, issues)


def _lay_over_entry(entries: List[LoadOrderEntry], position: int, raw: RawEntry, file: str, issues: Issues) -> None:
    """Lay an entry over the listed one of its folder: a stated `enabled` replaces, stated `options` are added as the last layer, and a stated placement moves it."""
    entry = _copy_entry(entries[position])
    if raw.enabled is not None:
        entry.enabled = raw.enabled
        entry.sources[FIELD_ENABLED] = file
    if raw.options is not None:
        entry.option_layers.append((file, raw.options))
    entries[position] = entry
    if raw.placement is not None:
        entry.sources[FIELD_PLACE] = file
        _place(entries, entry, raw, file, issues)


def _lay_over_baseline(entry: LoadOrderEntry, raw: RawEntry, file: str, issues: Issues) -> LoadOrderEntry:
    """Lay an entry's options over the baseline's entry. Turning it off, removing it, and moving it are each an issue and change nothing."""
    refused = (("turned off", raw.enabled is False), ("removed", raw.remove), ("moved", raw.placement is not None))
    for attempt, tried in refused:
        if tried:
            issues.add(file, f"{raw.stated}: the baseline cannot be {attempt}, so it stays on and first")
    entry = _copy_entry(entry)
    if raw.options is not None:
        entry.option_layers.append((file, raw.options))
    return entry


# CORE - LOAD ORDER FILES ---------------------------------------------------------------- #


def baseline_entry(path: str) -> LoadOrderEntry:
    """Give the entry of the baseline, which starts the load order of every profile, from its folder."""
    return LoadOrderEntry(path=path, is_baseline=True)


def read_load_order_file(file: str, home_folder: str, engine_root: str, issues: Issues) -> Optional[LoadOrderFile]:
    """Read a load order file, or give None when it is missing, or unusable (the last is reported)."""
    file = os.path.abspath(file)
    if not os.path.isfile(file):
        return None
    data, problem = read_json_object_or_problem(Path(file))
    if data is None:
        issues.add(file, f"the load order: {problem}")
        return None
    items = data.get(LOAD_ORDER_MODULES_KEY, [])
    if not isinstance(items, list):
        issues.add(file, "modules is not a list, so the load order is ignored")
        return None
    inherit = data.get("inherit", True)
    if not isinstance(inherit, bool):
        issues.add(file, "inherit is not true or false, so it is true")
        inherit = True
    entries = [raw for raw in (_raw_entry(item, file, home_folder, engine_root, issues) for item in items) if raw is not None]
    return LoadOrderFile(file=file, entries=entries, inherit=inherit)


def lay_over_list(inherited: List[LoadOrderEntry], order: LoadOrderFile, issues: Issues) -> List[LoadOrderEntry]:
    """Lay the entries of a file over an inherited list by the folder each path reaches, and give a new list. The inherited list is not changed. A file that does not inherit starts from the baseline alone, without the options of earlier files."""
    entries = [_copy_entry(entry) for entry in inherited] if order.inherit else [baseline_entry(entry.path) for entry in inherited if entry.is_baseline]
    stated_here: Set[str] = set()
    for raw in order.entries:
        position = _index_of(entries, raw.path)
        if position is not None and entries[position].is_baseline:
            entries[position] = _lay_over_baseline(entries[position], raw, order.file, issues)
            continue
        if raw.remove:
            if position is not None:
                del entries[position]
            continue
        if position is None:
            _introduce(entries, raw, order.file, issues)
        else:
            if real_path(raw.path) in stated_here:
                issues.add(order.file, f"{raw.stated} is listed twice in this file; the later entry is laid over the earlier")
            _lay_over_entry(entries, position, raw, order.file, issues)
        stated_here.add(real_path(raw.path))
    return entries
