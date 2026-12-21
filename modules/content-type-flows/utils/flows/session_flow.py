"""The flow of a session: a value of the session, kept in the session's folder of the state folder that the places file of the session's wired folder names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.scripts.script_session import ScriptSessionError, session_state_folder
from lib.files.python_file import load_python_file
from lib.sessions.values import read_values, session_id_of, set_value

flow_settings = load_python_file(Path(__file__).resolve().parent / "flow_settings.py", once=True)
read_default_flow = flow_settings.read_default_flow
validate = load_python_file(Path(__file__).resolve().parent / "validate.py", once=True)
NO_FLOW_NAME = validate.NO_FLOW_NAME

# TYPES ---------------------------------------------------------------- #


class SessionFlowError(Exception):
    """The session's flow cannot be read or kept, with the reason as its message."""


class FlowWriteError(SessionFlowError):
    """The session's values were found, and the flow could not be written in them."""


# CONSTANTS ---------------------------------------------------------------- #

FLOW_VALUE_NAME = "flow"
FLOW_LINE = "Flow: {flow}"
DEFAULT_FLOW_LINE = "Flow: {flow}, the project's default flow"
DEFAULT_CHOSEN_LINE = "Flow: none, the default behavior was chosen"
NOTHING_SELECTED_LINE = "Flow: none selected"

# HELPERS ---------------------------------------------------------------- #


def _state_folder_of(environ: Mapping[str, str]) -> Optional[Path]:
    """Give the state folder that the places file of the session's wired folder names, None when no wired folder is set, raising SessionFlowError for a places file that cannot be used."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return None
    try:
        return session_state_folder(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error


# CORE - SESSION FLOW ---------------------------------------------------------------- #


def current_flow(environ: Mapping[str, str]) -> str:
    """Give the session's flow, empty when none is kept or the session's values cannot be found."""
    session_id = session_id_of(environ)
    state_folder = _state_folder_of(environ)
    if session_id is None or state_folder is None:
        return ""
    return read_values(state_folder, session_id).get(FLOW_VALUE_NAME, "")


def effective_flow(environ: Mapping[str, str]) -> Tuple[str, bool]:
    """Give the flow that applies and whether it is the project's default flow: the session's flow when it has one, else the default flow, else empty. Raises SessionFlowError for a places file that cannot be used or a script started under no entry name."""
    flow = current_flow(environ)
    if flow:
        return flow, False
    try:
        default = read_default_flow(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error
    return default, bool(default)


def keep_flow(environ: Mapping[str, str], flow: str) -> None:
    """Keep a flow, or the word for no flow, as the session's flow, raising SessionFlowError when the session's values cannot be found or written."""
    session_id = session_id_of(environ)
    if session_id is None:
        raise SessionFlowError("no session: run the script in a session, where the session's identifier is set")
    state_folder = _state_folder_of(environ)
    if state_folder is None:
        raise SessionFlowError(f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        set_value(state_folder, session_id, FLOW_VALUE_NAME, flow)
    except OSError as error:
        raise FlowWriteError(f"the flow could not be kept: {error}") from error


def flow_name(flow: str) -> str:
    """Give the name of the session's flow, empty when no flow is selected or the default behavior was chosen."""
    return "" if flow == NO_FLOW_NAME else flow


def flow_line(flow: str, is_default_flow: bool = False) -> str:
    """Give the line that names the session's flow: a flow (marked when it is the project's default flow), the default behavior chosen, or nothing selected."""
    if not flow:
        return NOTHING_SELECTED_LINE
    if flow == NO_FLOW_NAME:
        return DEFAULT_CHOSEN_LINE
    return (DEFAULT_FLOW_LINE if is_default_flow else FLOW_LINE).format(flow=flow)
