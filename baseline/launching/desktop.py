"""The desktop-app setting: points the desktop app of a brand of agent at one wired folder for this machine, records it, and undoes it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from baseline.launching import startup_file, windows_path
from baseline.launching.launch_facts import DesktopFacts
from baseline.launching.path_entry import KIND_KEY, STARTUP_FILE_KIND, WINDOWS, Machine, load_record, remove_startup_entry, startup_entry, startup_file_for
from baseline.profiles.known import write_record

# TYPES ---------------------------------------------------------------- #


class DesktopRefusal(Exception):
    """A reason that the desktop-app setting cannot be made."""


# CONSTANTS ---------------------------------------------------------------- #

# The record's key for the desktop-app settings, by brand, and the kind of a setting on Windows
DESKTOP_KEY = "desktop"
USER_VARIABLE_KIND = "user_variable"

DESKTOP_COMMENT = "# Set by the engine for a desktop app. Unwiring everything removes these two lines."
DEFAULT_APP_LABEL = "the desktop app"
UNSET = "Unset"

# HELPERS ---------------------------------------------------------------- #


def desktop_block(variable: str, wired_folder: str) -> str:
    """Build the two lines that set the variable in a startup file."""
    return DESKTOP_COMMENT + "\n" + startup_file.export_line(variable, wired_folder)


def read_user_variable(variable: str, run: windows_path.PowerShellRunner) -> Optional[str]:
    """Read a user variable of Windows, or None when it is not set."""
    script = "$value = [Environment]::GetEnvironmentVariable(%s, 'User'); if ($null -eq $value) { '%s' } else { 'Set'; $value }" % (
        windows_path.powershell_literal(variable),
        UNSET,
    )
    state, value = windows_path.output_lines(run(script), 2)
    return None if state == UNSET else value


def write_user_variable(variable: str, value: Optional[str], run: windows_path.PowerShellRunner) -> None:
    """Set a user variable of Windows, or delete it when the value is None. Windows broadcasts the change by itself."""
    argument = "$null" if value is None else windows_path.powershell_literal(value)
    run("[Environment]::SetEnvironmentVariable(%s, %s, 'User')" % (windows_path.powershell_literal(variable), argument))


def _settings_of(record: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Give the record's desktop-app settings by brand, made an empty object in the record when they are missing or not an object."""
    settings = record.get(DESKTOP_KEY)
    if not isinstance(settings, dict):
        settings = record[DESKTOP_KEY] = {}
    return settings


def _undo(recorded: Dict[str, Any], run: windows_path.PowerShellRunner) -> List[str]:
    """Undo one recorded setting. A startup file whose block was edited keeps its lines, with a line that names them."""
    kind = recorded.get(KIND_KEY)
    if kind == STARTUP_FILE_KIND:
        return remove_startup_entry(recorded)
    if kind == USER_VARIABLE_KIND:
        write_user_variable(recorded["variable"], recorded.get("previous"), run)
    return []


def _earlier_value(variable: str, recorded: Optional[Dict[str, Any]], run: windows_path.PowerShellRunner) -> Optional[str]:
    """Give the value of the user variable from before the engine set it: the recorded one for the same variable, else what is set now. A recorded setting of another variable is undone first."""
    if recorded and recorded.get(KIND_KEY) == USER_VARIABLE_KIND:
        if recorded.get("variable") == variable:
            return recorded.get("previous")
        _undo(recorded, run)
    return read_user_variable(variable, run)


def _new_setting(variable: str, wired_folder: str, recorded: Optional[Dict[str, Any]], machine: Machine) -> Dict[str, Any]:
    """Set the variable to the wired folder on this machine, replacing a recorded setting, and give the entry to record without its identity."""
    if machine.platform == WINDOWS:
        previous = _earlier_value(variable, recorded, machine.run)
        write_user_variable(variable, wired_folder, machine.run)
        return {KIND_KEY: USER_VARIABLE_KIND, "previous": previous}
    if recorded and recorded.get(KIND_KEY) == STARTUP_FILE_KIND:
        _undo(recorded, machine.run)
    return startup_entry(startup_file_for(machine), desktop_block(variable, wired_folder))


def _loaded_record(engine_root: Path) -> Dict[str, Any]:
    """Read the record, or refuse when it cannot be read."""
    record, lines = load_record(engine_root)
    if record is None:
        raise DesktopRefusal(lines[0])
    return record


def _clear_brands(engine_root: Path, record: Dict[str, Any], brands: List[str], run: windows_path.PowerShellRunner) -> List[str]:
    """Undo the recorded settings of the brands given, write the record, and give the lines to show."""
    settings = _settings_of(record)
    lines: List[str] = []
    for name in brands:
        recorded = settings.pop(name)
        notes = _undo(recorded, run) if isinstance(recorded, dict) else []
        label = recorded.get("app_label", DEFAULT_APP_LABEL) if isinstance(recorded, dict) else DEFAULT_APP_LABEL
        lines += notes or [f"Removed the desktop-app setting of the brand {name}."]
        lines.append(f"Quit {label} completely and open it again.")
    write_record(engine_root, record)
    return lines


# CORE - DESKTOP SETTINGS ---------------------------------------------------------------- #


def set_desktop_setting(engine_root: Path, brand: str, desktop: DesktopFacts, profile_folder: Path, wired_folder: Path, machine: Machine) -> str:
    """Point the brand's desktop app at a wired folder, replacing its earlier setting, record it, and give the line to show."""
    if not desktop.variable:
        raise DesktopRefusal(f"the launch facts of the brand {brand!r} name no variable for its desktop app, so it has no setting to make")
    record = _loaded_record(engine_root)
    settings = _settings_of(record)
    label = desktop.app_label or DEFAULT_APP_LABEL
    entry = _new_setting(desktop.variable, str(wired_folder), settings.get(brand), machine)
    entry.update({"variable": desktop.variable, "app_label": label, "profile": str(profile_folder), "wired_folder": str(wired_folder)})
    settings[brand] = entry
    write_record(engine_root, record)
    return f"Set {desktop.variable} to {wired_folder} for the profile {profile_folder}. Quit {label} completely and open it again."


def clear_desktop_settings(engine_root: Path, brand: Optional[str], run: windows_path.PowerShellRunner) -> List[str]:
    """Undo the recorded setting of one brand, or of every brand when none is named, and give the lines to show."""
    record = _loaded_record(engine_root)
    settings = _settings_of(record)
    brands = [name for name in settings if brand is None or name == brand]
    if not brands:
        return ["No desktop-app setting is recorded for it, so nothing changed."]
    return _clear_brands(engine_root, record, brands, run)


def clear_profile_desktop_settings(engine_root: Path, profile_folder: Path, brand: Optional[str], run: windows_path.PowerShellRunner) -> List[str]:
    """Undo each recorded setting that points at a wired folder of one profile, only the one of a brand when it is named, and give the lines to show: none when nothing is recorded for it."""
    record = _loaded_record(engine_root)
    settings = _settings_of(record)
    folder = os.path.realpath(str(profile_folder))
    brands = [
        name
        for name, entry in settings.items()
        if isinstance(entry, dict) and entry.get("profile") and os.path.realpath(str(entry["profile"])) == folder and (brand is None or name == brand)
    ]
    if not brands:
        return []
    return _clear_brands(engine_root, record, brands, run)
