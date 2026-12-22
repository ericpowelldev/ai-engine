"""The settings file of the flow scripts: its key and check, its place in the wired folder, and the reading of the default flow.

The wiring writes the file into the module's folder of the wired folder, and a script reads it there, finding its folder by the module key of the folder it was started with.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Mapping

from baseline.features.entry.script_session import script_module_key
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import find_module_file
from lib.options.settings_file import read_settings, render_settings
from lib.sessions.flow import DEFAULT_FLOW_OPTION

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "flows.json"

# Every key of the settings file, each with its check.
SETTINGS_CHECKS: Dict[str, Callable[[Any], bool]] = {DEFAULT_FLOW_OPTION: lambda value: isinstance(value, str)}

# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def render_flow_settings(default_flow: str) -> str:
    """Render the settings file's text from the default flow's name, empty for none."""
    return render_settings({DEFAULT_FLOW_OPTION: default_flow})


def read_default_flow(environ: Mapping[str, str]) -> str:
    """Give the default flow from the settings file in the module's folder of the session's wired folder, empty when none is set, no wired folder is set, or the file is missing or unusable. Raises ScriptSessionError when the script was started with no module folder."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return ""
    path = find_module_file(Path(environ[WIRED_FOLDER_VARIABLE]), script_module_key(environ), SETTINGS_FILE_NAME)
    settings = read_settings(path, SETTINGS_CHECKS) if path is not None else None
    return settings[DEFAULT_FLOW_OPTION] if settings else ""
