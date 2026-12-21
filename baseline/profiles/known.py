"""The engine's `.local/` folder: the profiles this machine knows, and the record of what was written outside the engine."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from baseline.file_names import KNOWN_PROFILES_FILE_NAME, LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from lib.files.files import read_json_object, render_json_object, write_whole

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class KnownProfile:
    """One known profile: its name and the absolute path of its folder."""

    name: str
    path: str


# HELPERS ---------------------------------------------------------------- #


def _local_folder(engine_root: Path) -> Path:
    """Give the engine's `.local/` folder under a root."""
    return Path(engine_root) / LOCAL_FOLDER_NAME


def _entry_of(raw: object) -> "KnownProfile | None":
    """Make a known profile of one stored entry, or None when it lacks a name or a path as text."""
    if not isinstance(raw, dict):
        return None
    name, path = raw.get("name"), raw.get("path")
    if not isinstance(name, str) or not name or not isinstance(path, str) or not path:
        return None
    return KnownProfile(name, path)


def _same_folder(first: str, second: str) -> bool:
    """Tell whether two paths name one folder, however each is reached (a link or a different spelling)."""
    return os.path.realpath(first) == os.path.realpath(second)


def _write_entries(engine_root: Path, entries: List[KnownProfile]) -> None:
    """Write the list of known profiles whole."""
    value = {"profiles": [{"name": entry.name, "path": entry.path} for entry in entries]}
    write_whole(_local_folder(engine_root) / KNOWN_PROFILES_FILE_NAME, render_json_object(value))


# CORE - KNOWN PROFILES ---------------------------------------------------------------- #


def read_known_profiles(engine_root: Path) -> Tuple[List[KnownProfile], List[str]]:
    """Read every entry of the list as stored, changing nothing, giving them and a line when the list is unusable. A missing list is empty."""
    file = _local_folder(engine_root) / KNOWN_PROFILES_FILE_NAME
    if not file.is_file():
        return [], []
    try:
        data = read_json_object(file)
    except (OSError, ValueError) as error:
        return [], [f"{KNOWN_PROFILES_FILE_NAME} is unusable, so no profile is known: {error}"]
    stored = data.get("profiles", [])
    if not isinstance(stored, list):
        return [], [f"{KNOWN_PROFILES_FILE_NAME} has no list of profiles, so no profile is known"]
    entries = [entry for entry in (_entry_of(raw) for raw in stored) if entry is not None]
    return entries, []


def list_known_profiles(engine_root: Path) -> Tuple[List[KnownProfile], List[str]]:
    """List the known profiles in stored order, dropping each entry whose folder is gone. The lines hold one that names the dropped paths, and one when the list is unusable."""
    entries, lines = read_known_profiles(engine_root)
    present = [entry for entry in entries if os.path.isdir(entry.path)]
    gone = [entry.path for entry in entries if entry not in present]
    if gone:
        _write_entries(engine_root, present)
        lines.append(f"Removed from {KNOWN_PROFILES_FILE_NAME}, since their folders are gone: {', '.join(gone)}")
    return present, lines


def add_known_profile(engine_root: Path, name: str, folder: Path) -> List[str]:
    """Add a profile by its folder: an entry with the same folder is updated where it stands, so the order of the known profiles stays, and a new folder goes last. An unusable list is left as it is, with the line that says so."""
    path = os.path.abspath(str(folder))
    entries, lines = read_known_profiles(engine_root)
    if lines:
        return [f"{line}; the profile {path} was not added, so fix or remove {KNOWN_PROFILES_FILE_NAME} first" for line in lines]
    new_entry = KnownProfile(name, path)
    updated = [new_entry if _same_folder(entry.path, path) else entry for entry in entries]
    if new_entry not in updated:
        updated.append(new_entry)
    _write_entries(engine_root, list(dict.fromkeys(updated)))
    return []


def is_known_folder(known: List[KnownProfile], folder: str) -> bool:
    """Tell whether a folder is one of the known profiles' folders, whether or not it is reached through a link."""
    return any(_same_folder(entry.path, folder) for entry in known)


def read_record(engine_root: Path) -> dict:
    """Read the record of what was written outside the engine: empty when there is none, and OSError or ValueError when it cannot be read."""
    file = _local_folder(engine_root) / RECORD_FILE_NAME
    if not file.is_file():
        return {}
    return read_json_object(file)


def write_record(engine_root: Path, record: dict) -> None:
    """Write the record whole."""
    write_whole(_local_folder(engine_root) / RECORD_FILE_NAME, render_json_object(record))
