"""Read a load order file and lay its list over an inherited one, keeping the file each field of an entry comes from."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from baseline.file_names import MODULE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.profiles.profile_file import resolve_path
from lib.files.files import NotAnObjectError, read_json_object

# TYPES ---------------------------------------------------------------- #


@dataclass
class LoadOrderEntry:
    """One module of a resolved load order, with the file that each of its fields comes from."""

    name: str
    path: str
    enabled: bool = True
    sources: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RawEntry:
    """One entry as a file states it: a field it lacks is None (or False for `remove`)."""

    name: str
    path: Optional[str] = None
    enabled: Optional[bool] = None
    after: Optional[str] = None
    before: Optional[str] = None
    remove: bool = False


@dataclass(frozen=True)
class LoadOrderFile:
    """One load order file as read: its entries, whether they lay over the inherited list, and where it is."""

    file: str
    entries: List[RawEntry] = field(default_factory=list)
    inherit: bool = True


# CONSTANTS ---------------------------------------------------------------- #

FIELD_NAME = "name"
FIELD_PATH = "path"
FIELD_ENABLED = "enabled"
FIELD_PLACE = "place"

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


def _raw_entry(item: object, file: str, home_folder: str, issues: Issues) -> Optional[RawEntry]:
    """Read one entry of a file, or give None with an issue when it has no usable name."""
    if not isinstance(item, dict):
        issues.add(file, "an entry is not an object, so it is skipped")
        return None
    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        issues.add(file, "an entry has no name, so it is skipped")
        return None
    name = name.strip()
    path_text = _optional_text(item, FIELD_PATH, name, file, issues)
    return RawEntry(
        name=name,
        path=resolve_path(path_text, os.path.dirname(file), home_folder) if path_text else None,
        enabled=_optional_flag(item, FIELD_ENABLED, name, file, issues),
        after=_optional_text(item, "after", name, file, issues),
        before=_optional_text(item, "before", name, file, issues),
        remove=bool(_optional_flag(item, "remove", name, file, issues)),
    )


def _index_of(entries: List[LoadOrderEntry], name: str) -> Optional[int]:
    """Find the position of the entry with a name."""
    for position, entry in enumerate(entries):
        if entry.name == name:
            return position
    return None


def _has_module(path: str) -> bool:
    """Tell whether a folder holds a `module.json`."""
    return os.path.isfile(os.path.join(path, MODULE_FILE_NAME))


def entry_with_path(entries: List[LoadOrderEntry], path: str, name: str) -> Optional[LoadOrderEntry]:
    """Find another entry that loads the same folder, however each path reaches it."""
    real = os.path.realpath(path)
    return next((entry for entry in entries if entry.name != name and os.path.realpath(entry.path) == real), None)


def _target_of(raw: RawEntry, file: str, issues: Issues) -> Optional[tuple]:
    """Pick the side and the entry name that `after` or `before` states. `after` wins when both are stated."""
    if raw.after and raw.before:
        issues.add(file, f"{raw.name}: both after and before are stated, so before is ignored")
    if raw.after:
        return ("after", raw.after)
    if raw.before:
        return ("before", raw.before)
    return None


def _place(entries: List[LoadOrderEntry], entry: LoadOrderEntry, target: Optional[tuple], file: str, issues: Issues) -> None:
    """Put an entry beside its target, or at the end when the target is not in the list. An entry already listed leaves its old place first."""
    old = _index_of(entries, entry.name)
    if old is not None:
        del entries[old]
    if target is not None:
        side, target_name = target
        if target_name == entry.name:
            issues.add(file, f"{entry.name}: {side} names the entry itself, so it goes to the end")
        else:
            position = _index_of(entries, target_name)
            if position is not None:
                entries.insert(position + 1 if side == "after" else position, entry)
                return
            issues.add(file, f"{entry.name}: {side} names {target_name}, which the list lacks, so it goes to the end")
    entries.append(entry)


def _path_is_taken(entries: List[LoadOrderEntry], raw: RawEntry, file: str, issues: Issues) -> bool:
    """Tell whether another entry already loads the folder of an entry's path, with a warning when it does, since a module is unique by its path."""
    other = entry_with_path(entries, str(raw.path), raw.name)
    if other is None:
        return False
    issues.add(file, f"{raw.name}: {raw.path} is the module of the entry {other.name} already, so it is skipped")
    return True


def _introduce(entries: List[LoadOrderEntry], raw: RawEntry, file: str, issues: Issues) -> None:
    """Add a module that the list lacks, beside its target or at the end."""
    if raw.path is None:
        issues.add(file, f"{raw.name}: no path, and the inherited list lacks the name, so it is skipped")
        return
    if not _has_module(raw.path):
        issues.add(file, f"{raw.name}: {raw.path} has no {MODULE_FILE_NAME}, so it is skipped")
        return
    if _path_is_taken(entries, raw, file, issues):
        return
    entry = LoadOrderEntry(
        name=raw.name,
        path=raw.path,
        enabled=True if raw.enabled is None else raw.enabled,
        sources={key: file for key in (FIELD_NAME, FIELD_PATH, FIELD_ENABLED, FIELD_PLACE)},
    )
    _place(entries, entry, _target_of(raw, file, issues), file, issues)


def _lay_over_entry(entries: List[LoadOrderEntry], position: int, raw: RawEntry, file: str, issues: Issues) -> None:
    """Lay an entry over the listed one with its name: the fields it states replace, and the rest stay."""
    if raw.path is not None and not _has_module(raw.path):
        issues.add(file, f"{raw.name}: {raw.path} has no {MODULE_FILE_NAME}, so it is skipped")
        return
    if raw.path is not None and _path_is_taken(entries, raw, file, issues):
        return
    entry = dataclasses.replace(entries[position], sources=dict(entries[position].sources))
    if raw.path is not None:
        entry.path = raw.path
        entry.sources[FIELD_PATH] = file
    if raw.enabled is not None:
        entry.enabled = raw.enabled
        entry.sources[FIELD_ENABLED] = file
    entries[position] = entry
    target = _target_of(raw, file, issues)
    if target is not None:
        entry.sources[FIELD_PLACE] = file
        _place(entries, entry, target, file, issues)


# CORE - LOAD ORDER FILES ---------------------------------------------------------------- #


def read_load_order_file(file: str, home_folder: str, issues: Issues) -> Optional[LoadOrderFile]:
    """Read a load order file, or give None when it is missing, or unusable (the last is reported)."""
    file = os.path.abspath(file)
    if not os.path.isfile(file):
        return None
    try:
        data = read_json_object(file)
    except NotAnObjectError:
        issues.add(file, "the load order does not hold an object, so it is ignored")
        return None
    except (OSError, ValueError) as error:
        issues.add(file, f"cannot read the load order: {error}")
        return None
    items = data.get("modules", [])
    if not isinstance(items, list):
        issues.add(file, "modules is not a list, so the load order is ignored")
        return None
    inherit = data.get("inherit", True)
    if not isinstance(inherit, bool):
        issues.add(file, "inherit is not true or false, so it is true")
        inherit = True
    entries = [raw for raw in (_raw_entry(item, file, home_folder, issues) for item in items) if raw is not None]
    return LoadOrderFile(file=file, entries=entries, inherit=inherit)


def lay_over_list(inherited: List[LoadOrderEntry], order: LoadOrderFile, issues: Issues) -> List[LoadOrderEntry]:
    """Lay the entries of a file over an inherited list by name and give a new list. The inherited list is not changed."""
    entries = [] if not order.inherit else [dataclasses.replace(entry, sources=dict(entry.sources)) for entry in inherited]
    for raw in order.entries:
        position = _index_of(entries, raw.name)
        if raw.remove:
            if position is not None:
                del entries[position]
        elif position is None:
            _introduce(entries, raw, order.file, issues)
        else:
            _lay_over_entry(entries, position, raw, order.file, issues)
    return entries


def lay_over_file(inherited: List[LoadOrderEntry], file: str, home_folder: str, issues: Issues) -> List[LoadOrderEntry]:
    """Read a load order file and lay it over an inherited list. A missing or unusable file leaves a copy of the list."""
    order = read_load_order_file(file, home_folder, issues)
    if order is None:
        return [dataclasses.replace(entry, sources=dict(entry.sources)) for entry in inherited]
    return lay_over_list(inherited, order, issues)
