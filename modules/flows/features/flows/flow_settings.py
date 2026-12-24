"""The settings file of the flow scripts: its keys and checks, its place in the wired folder, and the reading of the starting flow and of the flows that can be selected.

The wiring writes the file into the module's folder of the wired folder, and a script reads it there, finding its folder by the module key of the folder it was started with.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Sequence

from baseline.features.entry.script_session import script_module_key
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.wired_folder.places import find_module_file
from lib.forms.handed import is_text
from lib.options.settings_file import read_settings, render_settings
from lib.sessions.flow import DEFAULT_FLOW, STARTING_FLOW_OPTION

# CONSTANTS ---------------------------------------------------------------- #

SETTINGS_FILE_NAME = "flows.json"
FLOWS_KEY = "flows"

# Every key of the settings file, each with its check.
SETTINGS_CHECKS: Dict[str, Callable[[Any], bool]] = {
    STARTING_FLOW_OPTION: is_text,
    FLOWS_KEY: lambda value: isinstance(value, list) and all(is_text(flow) for flow in value),
}

# HELPERS ---------------------------------------------------------------- #


def _read_setting(environ: Mapping[str, str], key: str, fallback: Any) -> Any:
    """Give one key of the settings file in the module's folder of the session's wired folder, or the fallback when no wired folder is set or the file or the key is missing or unusable. Raises ScriptSessionError when the script was started with no module folder."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return fallback
    path = find_module_file(Path(environ[WIRED_FOLDER_VARIABLE]), script_module_key(environ), SETTINGS_FILE_NAME)
    settings = read_settings(path, {key: SETTINGS_CHECKS[key]}) if path is not None else None
    return settings[key] if settings else fallback


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def render_flow_settings(starting_flow: str, flows: Sequence[str]) -> str:
    """Render the settings file's text from the starting flow's name and the names of the routed flows."""
    return render_settings({STARTING_FLOW_OPTION: starting_flow, FLOWS_KEY: list(flows)})


def read_starting_flow(environ: Mapping[str, str]) -> str:
    """Give the starting flow, the default flow when the settings give none. Raises ScriptSessionError when the script was started with no module folder."""
    return _read_setting(environ, STARTING_FLOW_OPTION, DEFAULT_FLOW)


def read_selectable_flows(environ: Mapping[str, str]) -> List[str]:
    """Give the flows that a session can select: the default flow, then each routed flow that the settings give. Raises ScriptSessionError when the script was started with no module folder."""
    return [DEFAULT_FLOW, *_read_setting(environ, FLOWS_KEY, [])]
