"""The launcher files in the engine's `.local/bin/`: one per profile and brand, written and removed through the record, and the lines that tell the architect how to put their folder on the path."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.file_names import LOCAL_FOLDER_NAME, RECORD_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.launching.launch_facts import LaunchFacts
from baseline.features.launching.launcher_texts import launcher_texts
from baseline.features.launching.machine import WINDOWS, Machine, bin_folder_of
from baseline.features.launching.shell_lines import export_line, powershell_literal
from baseline.features.profiles.brands import brands_of_profile
from baseline.features.profiles.known import is_known_folder, list_known_profiles
from baseline.features.profiles.resolve import read_named_profile
from baseline.features.wired_folder.log import fingerprint
from lib.files.files import once_closed, read_json_object, render_json_object, write_whole
from lib.names.names import launcher_name, launcher_name_issue, real_path
from lib.names.system_paths import same_path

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

# The line before the path line, by platform: the architect adds the line once on a machine.
POSIX_PATH_INTRO = "Add this line once on this machine to the startup file of your shell, then open a new terminal, so that the launchers start in any folder:"
WINDOWS_PATH_INTRO = "Run this line once on this machine in PowerShell, then open a new terminal, so that the launchers start in any folder:"

# HELPERS ---------------------------------------------------------------- #


def _recorded_launchers(record: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    """Give the record's launcher entries, made an empty object in the record when they are missing or not an object."""
    entries = record.get(LAUNCHERS_KEY)
    if not isinstance(entries, dict):
        entries = record[LAUNCHERS_KEY] = {}
    return entries


def launcher_clash_line(first_folder: str, second_folder: str, launcher: str, brand: str) -> str:
    """Give the line that says a profile gets no launcher for a brand because a profile known before it would have the same launcher name."""
    return f"the profiles {first_folder} and {second_folder} would both have the launcher {launcher!r}; {first_folder}, known first, keeps it, so {second_folder} gets no launcher for the brand {brand!r}"


def _launchers_known_before(engine_root: Path, profile_folder: str, home_folder: str, environ: Optional[Mapping[str, str]]) -> Tuple[Dict[str, str], List[str]]:
    """Map each launcher name that a profile known before this one would have to that profile's folder, the first one keeping it, with its name read from its `profile.json` and its brands from its load order. Give the lines of reading the known profiles too."""
    known, lines = list_known_profiles(engine_root)
    taken: Dict[str, str] = {}
    for entry in known:
        if is_known_folder([entry], profile_folder):
            break
        profile = read_named_profile(entry.path, Issues(), engine_root=str(engine_root), home_folder=home_folder, environ=environ or os.environ)
        if profile is None:
            continue
        for brand in brands_of_profile(entry.path, home_folder, str(engine_root), environ):
            taken.setdefault(launcher_name(brand, profile.name), entry.path)
    return taken, lines


def _wanted_files(
    engine_root: Path,
    profile_folder: str,
    profile_name: str,
    brands: Sequence[str],
    facts: Mapping[str, LaunchFacts],
    platform: str,
    taken: Mapping[str, str],
) -> Tuple[WantedFiles, List[str]]:
    """List the launcher files of a profile for the brands that have launch facts, a launcher name that works, and a launcher name that no profile known before it would have, with a line for each brand that gets none."""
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
        if name in taken:
            lines.append(launcher_clash_line(taken[name], profile_folder, name, brand))
            continue
        for file_name, text in launcher_texts(platform, name, engine_root, Path(profile_folder), brand, facts[brand].program).items():
            wanted[file_name] = (brand, text)
    return wanted, lines


def _write_wanted(record: Dict[str, Any], wanted: WantedFiles, bin_folder: Path, profile_folder: str) -> List[str]:
    """Write each wanted file whose text differs, and record it. A file that the record does not list, or lists for another profile, is left alone with a line."""
    entries = _recorded_launchers(record)
    lines: List[str] = []
    for file_name, (brand, text) in wanted.items():
        file = bin_folder / file_name
        entry = entries.get(file_name)
        if entry is not None and not same_path(_profile_of(entry), profile_folder):
            lines.append(f"{file} is the launcher of the profile {entry.get(PROFILE_KEY)}, so it is not written for {profile_folder}")
            continue
        if entry is None and (file.exists() or file.is_symlink()):
            lines.append(f"{file} is not in the record, so it is left alone and this launcher is not written")
            continue
        content = text.encode("utf-8")
        if file.is_symlink() or not file.is_file() or file.read_bytes() != content:
            created = entry is None
            try:
                write_whole(file, text)
                os.chmod(file, EXECUTABLE_MODE)
            except OSError as error:
                lines.append(f"{file} was not written: {error}")
                if created:
                    try:
                        once_closed(lambda: file.unlink(missing_ok=True))
                    except OSError:
                        pass
                continue
        entries[file_name] = {PROFILE_KEY: profile_folder, BRAND_KEY: brand, HASH_KEY: fingerprint(content)}
    return lines


def _remove_recorded(record: Dict[str, Any], bin_folder: Path, chosen: Callable[[str, Dict[str, str]], bool]) -> Tuple[List[str], List[str]]:
    """Remove each recorded launcher file that is chosen, and drop it from the record. A file changed since it was written stays in place, with a line. Give the names removed and the lines."""
    entries = _recorded_launchers(record)
    removed: List[str] = []
    lines: List[str] = []
    for file_name in [name for name, entry in entries.items() if chosen(name, entry)]:
        entry = entries[file_name]
        file = bin_folder / file_name
        try:
            if not file.is_file():
                del entries[file_name]
                continue
            if fingerprint(file.read_bytes()) == entry.get(HASH_KEY):
                once_closed(file.unlink)
                removed.append(file_name)
            else:
                lines.append(f"{file} changed since it was written, so it is left in place")
        except OSError as error:
            lines.append(f"{file} was not removed: {error}")
            continue
        del entries[file_name]
    return removed, lines


def _save_record(engine_root: Path, record: Dict[str, Any]) -> List[str]:
    """Write the record of launchers, giving a line when it cannot be written."""
    try:
        write_record(engine_root, record)
    except OSError as error:
        return [f"the record of launchers could not be written: {error}"]
    return []


def _profile_of(entry: Any) -> str:
    """Give the profile folder of a recorded entry, or empty text when it has none."""
    return entry.get(PROFILE_KEY, "") if isinstance(entry, dict) else ""


# CORE - RECORD ---------------------------------------------------------------- #


def read_record(engine_root: Path) -> dict:
    """Read the record of the launchers: empty when there is none, and OSError or ValueError when it cannot be read."""
    file = Path(engine_root) / LOCAL_FOLDER_NAME / RECORD_FILE_NAME
    if not file.is_file():
        return {}
    return read_json_object(file)


def write_record(engine_root: Path, record: dict) -> None:
    """Write the record whole."""
    write_whole(Path(engine_root) / LOCAL_FOLDER_NAME / RECORD_FILE_NAME, render_json_object(record))


def load_record(engine_root: Path) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Read the record, or give None with a line when it cannot be read, so that nothing recorded is written over."""
    try:
        return read_record(engine_root), []
    except (OSError, ValueError) as error:
        return None, [f"{RECORD_FILE_NAME} cannot be read, so no launcher is written or removed: {error}"]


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
    lines += _save_record(engine_root, record)
    summary = f"Removed the launchers {', '.join(removed) or '(none left on disk)'}, since the folders of their profiles are gone: {', '.join(gone)}"
    return [summary] + lines


def remove_profile_launchers(engine_root: Path, profile_folder: Path, brand: Optional[str] = None) -> List[str]:
    """Remove the recorded launchers of one profile, only those of one brand when it is named."""
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    folder = os.path.abspath(str(profile_folder))

    def chosen(_name: str, entry: Dict[str, str]) -> bool:
        """Tell whether a recorded launcher is one of the profile, and of the brand when one is given."""
        return same_path(_profile_of(entry), folder) and (brand is None or entry.get(BRAND_KEY) == brand)

    _, lines = _remove_recorded(record, bin_folder_of(engine_root), chosen)
    return lines + _save_record(engine_root, record)


def remove_all_launchers(engine_root: Path) -> List[str]:
    """Remove every recorded launcher."""
    record, lines = load_record(engine_root)
    if record is None:
        return lines
    _, lines = _remove_recorded(record, bin_folder_of(engine_root), lambda _name, _entry: True)
    return lines + _save_record(engine_root, record)


# CORE - PATH LINES ---------------------------------------------------------------- #


def on_path(folder: Path, path_value: str) -> bool:
    """Tell whether a folder is one of the entries of a path value, both compared as real paths."""
    wanted = real_path(folder)
    return any(real_path(entry) == wanted for entry in path_value.split(os.pathsep) if entry)


def path_lines(bin_folder: Path, platform: str, path_value: str) -> List[str]:
    """Give the two lines that tell the architect how to put the launcher folder on this machine's path, or none when the path value already holds it."""
    if on_path(bin_folder, path_value):
        return []
    if platform == WINDOWS:
        addition = powershell_literal(";" + str(bin_folder))
        return [WINDOWS_PATH_INTRO, f"[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'User') + {addition}, 'User')"]
    return [POSIX_PATH_INTRO, export_line("PATH", str(bin_folder), keep_before="$PATH:")]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def write_profile_launchers(
    engine_root: Path,
    profile_folder: Path,
    profile_name: str,
    brands: Sequence[str],
    facts: Mapping[str, LaunchFacts],
    machine: Machine,
    environ: Optional[Mapping[str, str]] = None,
) -> List[str]:
    """Write the launchers of one profile for its brands, and remove its launchers of brands it no longer has. The environment, the process's own when none is given, fills the envs of the known profiles. Give the lines to show."""
    lines = remove_launchers_of_gone_profiles(engine_root)
    record, more = load_record(engine_root)
    if record is None:
        return lines + more
    folder = os.path.abspath(str(profile_folder))
    bin_folder = bin_folder_of(engine_root)
    taken, more = _launchers_known_before(engine_root, folder, str(machine.home), environ)
    lines += more
    wanted, more = _wanted_files(engine_root, folder, profile_name, brands, facts, machine.platform, taken)
    lines += more
    lines += _remove_recorded(record, bin_folder, lambda name, entry: same_path(_profile_of(entry), folder) and name not in wanted)[1]
    lines += _write_wanted(record, wanted, bin_folder, folder)
    return lines + _save_record(engine_root, record)
