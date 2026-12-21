"""The settings file of the flow scripts: its key and check, its place in the wired folder, and the reading of the project's default flow.

The wiring writes the file into the folder of the wired folder named for the module's entry, and a script reads it under the entry name it was started under.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Mapping

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import script_entry_name
from lib.options.settings_file import read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "flows.json"
DEFAULT_FLOW = "default_flow"

# Every key of the settings file, each with its check.
SETTINGS_CHECKS: Dict[str, Callable[[Any], bool]] = {DEFAULT_FLOW: lambda value: isinstance(value, str)}

# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def settings_path(entry_name: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's entry."""
    return f"{entry_name}/{SETTINGS_FILE_NAME}"


def render_flow_settings(default_flow: str) -> str:
    """Render the settings file's text from the default flow's name, empty for none."""
    return render_settings({DEFAULT_FLOW: default_flow})


def read_default_flow(environ: Mapping[str, str]) -> str:
    """Give the project's default flow from the settings file of the script's entry in the session's wired folder, empty when none is set, no wired folder is set, or the file is missing or unusable. Raises ScriptSessionError when the script was started under no entry name."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return ""
    settings = read_settings(Path(environ[WIRED_FOLDER_VARIABLE]) / settings_path(script_entry_name(environ)), SETTINGS_CHECKS)
    return settings[DEFAULT_FLOW] if settings else ""
