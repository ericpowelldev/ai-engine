"""usage_settings.py: the settings file that the wiring writes for the usage scripts and the scripts read, and the wired folder and the module a script works for.

It imports only the engine's library and the baseline's reading of a script's session, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_session import ScriptSessionError, script_module_key
from lib.forms.handed import is_text
from lib.names.names import module_file_path
from lib.options.settings_file import STATE_FOLDER_KEY, TRANSCRIPT_READER_KEY, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

# The settings file, by its name in the folder of the wired folder named for the module's key, and its keys.
SETTINGS_FILE_NAME = "usage.json"
LEDGER_FOLDER_KEY = "ledger_folder"
PROFILE_KEY = "profile"
PROJECT_KEY = "project"

# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def ledger_folder_of(module_data_folder: str, module_key: str) -> Path:
    """Give the ledger's folder: the module's own folder in the profile's folder of module data."""
    return Path(module_data_folder) / module_key


def settings_path(module_key: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's key."""
    return module_file_path(module_key, SETTINGS_FILE_NAME)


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


def read_usage_settings(wired_folder: Path, module_key: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module in a wired folder, or give None when it is missing or not of the form that `render_usage_settings` writes."""
    checks = {
        LEDGER_FOLDER_KEY: is_text,
        STATE_FOLDER_KEY: is_text,
        TRANSCRIPT_READER_KEY: is_text,
        PROFILE_KEY: is_text,
        PROJECT_KEY: lambda value: value == "" or is_text(value),
    }
    return read_settings(Path(wired_folder) / settings_path(module_key), checks)


def script_usage_settings(wired_folder: Path, environ: Mapping[str, str]) -> Optional[Dict[str, Any]]:
    """Read the settings file of the script's own module in a wired folder, or give None when the script was started with no module folder or the file is unusable."""
    try:
        module_key = script_module_key(environ)
    except ScriptSessionError:
        return None
    return read_usage_settings(wired_folder, module_key)


def session_wired_folder(environ: Mapping[str, str]) -> Optional[Path]:
    """Give the session's wired folder, or None when it is not known."""
    folder = environ.get(WIRED_FOLDER_VARIABLE, "")
    return Path(folder) if folder else None
