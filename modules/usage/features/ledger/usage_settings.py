"""usage_settings.py: the settings file that the wiring writes for the usage scripts and the scripts read, and the wired folder and the module a script works for.

It imports only the engine's library and the baseline's reading of a script's session, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_session import ScriptSessionError, script_module_key
from baseline.features.wired_folder.places import find_module_file
from lib.forms.handed import is_text
from lib.options.settings_file import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

# The settings file, by its name in the module's folder of the wired folder, and its keys.
SETTINGS_FILE_NAME = "usage.json"
LEDGER_FOLDER_KEY = "ledger_folder"
PROFILE_KEY = "profile"
PROJECT_KEY = "project"
STARTING_FLOW_KEY = "starting_flow"

# HELPERS ---------------------------------------------------------------- #


def _is_text_or_empty(value: Any) -> bool:
    """Tell whether a value is an empty text or a text with something in it."""
    return value == "" or is_text(value)


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def render_usage_settings(ledger_folder: Path, sessions_folder: str, transcript_reader: str, profile: str, project: str, starting_flow: str) -> str:
    """Render the settings file's text: the ledger's folder, the sessions folder, the path of the transcript reader, the labels of every line, and the starting flow, which labels a session that has selected none."""
    values = {
        LEDGER_FOLDER_KEY: str(ledger_folder),
        SESSIONS_FOLDER_KEY: sessions_folder,
        TRANSCRIPT_READER_KEY: transcript_reader,
        PROFILE_KEY: profile,
        PROJECT_KEY: project,
        STARTING_FLOW_KEY: starting_flow,
    }
    return render_settings(values)


def read_usage_settings(wired_folder: Path, module_key: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module in a wired folder, or give None when it is missing or not of the form that `render_usage_settings` writes."""
    checks = {
        LEDGER_FOLDER_KEY: is_text,
        SESSIONS_FOLDER_KEY: is_text,
        TRANSCRIPT_READER_KEY: is_text,
        PROFILE_KEY: is_text,
        PROJECT_KEY: _is_text_or_empty,
        STARTING_FLOW_KEY: _is_text_or_empty,
    }
    path = find_module_file(wired_folder, module_key, SETTINGS_FILE_NAME)
    return read_settings(path, checks) if path is not None else None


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
