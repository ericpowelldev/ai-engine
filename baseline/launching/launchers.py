"""The launcher files in the engine's `.local/bin/`: one per profile and brand, written and removed through the record."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.launching.launch_facts import LaunchFacts
from baseline.launching.launcher_texts import launcher_texts
from baseline.launching.path_entry import Machine, bin_folder_of, load_record, put_on_path
from baseline.profiles.known import list_known_profiles, write_record
from lib.files.files import write_whole
from lib.names.names import launcher_name, launcher_name_issue

# TYPES ---------------------------------------------------------------- #

# A file of a launcher by its name, with its brand and its text.
WantedFiles = Dict[str, Tuple[str, str]]

# CONSTANTS ---------------------------------------------------------------- #

# The record's key for the launcher files, and the keys of one entry
LAUNCHERS_KEY = "launchers"
PROFILE_KEY = "profile"
BRAND_KEY = "brand"
HASH_KEY = "hash"

EXECUTABLE_MODE = 0o755

# HELPERS ---------------------------------------------------------------- #


def _text_hash(content: bytes) -> str:
    """Hash the bytes of a launcher file."""
    return hashlib.sha256(content).hexdigest()


def _recorded_launchers(record: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    """Give the record's launcher entries, made an empty object in the record when they are missing or not an object."""
    entries = record.get(LAUNCHERS_KEY)
    if not isinstance(entries, dict):
        entries = record[LAUNCHERS_KEY] = {}
    return entries


def _name_taken_line(engine_root: Path, profile_name: str, profile_folder: str) -> Tuple[bool, List[str]]:
    """Tell whether an earlier known profile has the name, with the line that says so, and the lines of reading the known profiles."""
    known, lines = list_known_profiles(engine_root)
    first = next((profile for profile in known if profile.name == profile_name), None)
    if first is None or first.path == profile_folder:
        return False, lines
    return True, lines + [f"the profile {profile_folder} has the name {profile_name!r} of the known profile {first.path}, so it gets no launcher"]


def _wanted_files(
    engine_root: Path,
    profile_folder: str,
    profile_name: str,
    brands: Sequence[str],
    facts: Mapping[str, LaunchFacts],
    platform: str,
) -> Tuple[WantedFiles, List[str]]:
    """List the launcher files of a profile for the brands that have launch facts and a launcher name that works, with a line for each brand that gets none."""
    wanted: WantedFiles = {}
    lines: List[str] = []
    for brand in brands:
        if brand not in facts:
            lines.append(f"no loaded module hands launch facts for the brand {brand!r}, so the profile {profile_name!r} gets no launcher for it")
            continue
        problem = launcher_name_issue(brand, profile_name, (bin_folder_of(engine_root),))
        if problem:
            lines.append(f"the profile {profile_folder} gets no launcher for the brand {brand!r}: {problem}")
            continue
        name = launcher_name(brand, profile_name)
        for file_name, text in launcher_texts(platform, name, engine_root, Path(profile_folder), brand).items():
            wanted[file_name] = (brand, text)
    return wanted, lines


def _write_wanted(record: Dict[str, Any], wanted: WantedFiles, bin_folder: Path, profile_folder: str) -> List[str]:
    """Write each wanted file whose text differs, and record it. A file that the record does not list, or lists for another profile, is left alone with a line."""
    entries = _recorded_launchers(record)
    lines: List[str] = []
    for file_name, (brand, text) in wanted.items():
        file = bin_folder / file_name
        entry = entries.get(file_name)
        if entry is not None and entry.get(PROFILE_KEY) != profile_folder:
            lines.append(f"{file} is the launcher of the profile {entry.get(PROFILE_KEY)}, so it is not written for {profile_folder}")
            continue
        if entry is None and (file.exists() or file.is_symlink()):
            lines.append(f"{file} is not in the record, so it is left alone and this launcher is not written")
            continue
        content = text.encode("utf-8")
        if file.is_symlink() or not file.is_file() or file.read_bytes() != content:
            write_whole(file, text)
            os.chmod(file, EXECUTABLE_MODE)
        entries[file_name] = {PROFILE_KEY: profile_folder, BRAND_KEY: brand, HASH_KEY: _text_hash(content)}
    return lines


def _remove_recorded(record: Dict[str, Any], bin_folder: Path, chosen: Callable[[str, Dict[str, str]], bool]) -> Tuple[List[str], List[str]]:
    """Remove each recorded launcher file that is chosen, and drop it from the record. A file changed since it was written stays in place, with a line. Give the names removed and the lines."""
    entries = _recorded_launchers(record)
    removed: List[str] = []
    lines: List[str] = []
    for file_name in [name for name, entry in entries.items() if chosen(name, entry)]:
        entry = entries.pop(file_name)
        file = bin_folder / file_name
        if not file.is_file():
            continue
        if _text_hash(file.read_bytes()) == entry.get(HASH_KEY):
            file.unlink()
            removed.append(file_name)
        else:
            lines.append(f"{file} changed since it was written, so it is left in place")
    return removed, lines


def _profile_of(entry: Any) -> str:
    """Give the profile folder of a recorded entry, or empty text when it has none."""
    return entry.get(PROFILE_KEY, "") if isinstance(entry, dict) else ""


# CORE - PROFILE LAUNCHERS ---------------------------------------------------------------- #


def remove_launchers_of_gone_profiles(engine_root: Path) -> List[str]:
    """Remove the launchers of each profile whose folder is gone, with one line that names them."""
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    gone = sorted({_profile_of(entry) for entry in _recorded_launchers(record).values() if not os.path.isdir(_profile_of(entry))})
    if not gone:
        return lines
    removed, lines = _remove_recorded(record, bin_folder_of(engine_root), lambda _name, entry: _profile_of(entry) in gone)
    write_record(engine_root, record)
    summary = f"Removed the launchers {', '.join(removed) or '(none left on disk)'}, since the folders of their profiles are gone: {', '.join(gone)}"
    return [summary] + lines


def remove_profile_launchers(engine_root: Path, profile_folder: Path, brand: Optional[str] = None) -> List[str]:
    """Remove the recorded launchers of one profile, only those of one brand when it is named."""
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    folder = os.path.abspath(str(profile_folder))

    def chosen(_name: str, entry: Dict[str, str]) -> bool:
        return _profile_of(entry) == folder and (brand is None or entry.get(BRAND_KEY) == brand)

    _, lines = _remove_recorded(record, bin_folder_of(engine_root), chosen)
    write_record(engine_root, record)
    return lines


def remove_all_launchers(engine_root: Path) -> List[str]:
    """Remove every recorded launcher."""
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    _, lines = _remove_recorded(record, bin_folder_of(engine_root), lambda _name, _entry: True)
    write_record(engine_root, record)
    return lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_profile_launchers(
    engine_root: Path,
    profile_folder: Path,
    profile_name: str,
    brands: Sequence[str],
    facts: Mapping[str, LaunchFacts],
    machine: Machine,
) -> List[str]:
    """Write the launchers of one profile for its brands, remove its launchers of brands it no longer has, and put the launcher folder on the machine's path with the first one. Give the lines to show."""
    lines = remove_launchers_of_gone_profiles(engine_root)
    record, more = load_record(engine_root)
    if record is None:
        return lines + more
    folder = os.path.abspath(str(profile_folder))
    bin_folder = bin_folder_of(engine_root)
    taken, more = _name_taken_line(engine_root, profile_name, folder)
    lines += more
    wanted: WantedFiles = {}
    if not taken:
        wanted, more = _wanted_files(engine_root, folder, profile_name, brands, facts, machine.platform)
        lines += more
    try:
        lines += _remove_recorded(record, bin_folder, lambda name, entry: _profile_of(entry) == folder and name not in wanted)[1]
        lines += _write_wanted(record, wanted, bin_folder, folder)
        if any(_profile_of(entry) == folder for entry in _recorded_launchers(record).values()):
            lines += put_on_path(record, bin_folder, machine)
    finally:
        write_record(engine_root, record)
    return lines
