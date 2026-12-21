"""usage_settings.py: the settings file that the wiring writes for the usage scripts and the scripts read, and the wired folder and the entry a script works for.

It imports only the engine's library and the baseline's reading of a script's session, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import ScriptSessionError, script_entry_name
from lib.options.number_checks import is_filled_text
from lib.options.settings_file import read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

# The settings file, by its name in the folder of the wired folder named for the module's entry, and its keys.
SETTINGS_FILE_NAME = "usage.json"
LEDGER_FOLDER_KEY = "ledger_folder"
STATE_FOLDER_KEY = "state_folder"
TRANSCRIPT_READER_KEY = "transcript_reader"
PROFILE_KEY = "profile"
PROJECT_KEY = "project"

# HELPERS ---------------------------------------------------------------- #


def is_text(value: Any) -> bool:
    """Tell whether a value is a text, empty or not."""
    return isinstance(value, str)


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def ledger_folder_of(module_data_folder: str, entry_name: str) -> Path:
    """Give the ledger's folder: the module's own folder in the profile's folder of module data."""
    return Path(module_data_folder) / entry_name


def settings_path(entry_name: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's entry."""
    return f"{entry_name}/{SETTINGS_FILE_NAME}"


def render_usage_settings(ledger_folder: Path, state_folder: str, transcript_reader: str, profile: str, project: str) -> str:
    """Render the settings file's text: the ledger's folder, the state folder, the path of the transcript reader, and the labels of every line."""
    values = {
        LEDGER_FOLDER_KEY: str(ledger_folder),
        STATE_FOLDER_KEY: state_folder,
        TRANSCRIPT_READER_KEY: transcript_reader,
        PROFILE_KEY: profile,
        PROJECT_KEY: project,
    }
    return render_settings(values)


def read_usage_settings(wired_folder: Path, entry_name: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module's entry in a wired folder, or give None when it is missing or not of the form that `render_usage_settings` writes."""
    checks = {
        LEDGER_FOLDER_KEY: is_filled_text,
        STATE_FOLDER_KEY: is_filled_text,
        TRANSCRIPT_READER_KEY: is_filled_text,
        PROFILE_KEY: is_filled_text,
        PROJECT_KEY: is_text,
    }
    return read_settings(Path(wired_folder) / settings_path(entry_name), checks)


def script_usage_settings(wired_folder: Path, environ: Mapping[str, str]) -> Optional[Dict[str, Any]]:
    """Read the settings file of the script's own entry in a wired folder, or give None when the script was started under no entry name or the file is unusable."""
    try:
        entry_name = script_entry_name(environ)
    except ScriptSessionError:
        return None
    return read_usage_settings(wired_folder, entry_name)


def wired_folder_of(given: Optional[str], environ: Mapping[str, str]) -> Optional[Path]:
    """Give the wired folder given on the command line, else the session's, or None when neither is known."""
    folder = given or environ.get(WIRED_FOLDER_VARIABLE, "")
    return Path(folder) if folder else None
