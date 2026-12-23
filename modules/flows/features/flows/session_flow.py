"""The flow of a session: a value of the session, kept in the session's folder of the sessions folder that the places file of the session's wired folder names, else the default flow that the wiring kept."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.features.entry.script_session import ScriptSessionError, script_sessions_folder
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.sessions.flow import FLOW_VALUE_NAME, flow_in_effect, session_flow
from lib.sessions.values import DamagedValuesError, session_id_of, set_value

from .flow_settings import read_default_flow

# TYPES ---------------------------------------------------------------- #


class SessionFlowError(Exception):
    """The session's flow cannot be read or kept, with the reason as its message."""


class FlowWriteError(SessionFlowError):
    """The session's values were found, and the flow could not be written in them."""


# CONSTANTS ---------------------------------------------------------------- #

FLOW_LINE = "Flow: {flow}"
DEFAULT_FLOW_LINE = "Flow: {flow}, the default flow"
NOTHING_SELECTED_LINE = "Flow: no flow selected"

# HELPERS ---------------------------------------------------------------- #


def _sessions_folder_of(environ: Mapping[str, str]) -> Optional[Path]:
    """Give the sessions folder that the places file of the session's wired folder names, None when no wired folder is set, raising SessionFlowError for a places file that cannot be used."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return None
    try:
        return script_sessions_folder(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error


# CORE - SESSION FLOW ---------------------------------------------------------------- #


def current_flow(environ: Mapping[str, str]) -> str:
    """Give the session's flow, empty when none is kept or no session identifier or wired folder is set. Raises SessionFlowError for a places file that cannot be used, even with no identifier, or a damaged values file."""
    session_id = session_id_of(environ)
    sessions_folder = _sessions_folder_of(environ)
    if session_id is None or sessions_folder is None:
        return ""
    try:
        return session_flow(sessions_folder, session_id)
    except DamagedValuesError as error:
        raise SessionFlowError(str(error)) from error


def effective_flow(environ: Mapping[str, str]) -> Tuple[str, bool]:
    """Give the flow that applies and whether it is the default flow: the session's flow when it has one, else the option `default_flow` that the wiring kept, else empty. Raises SessionFlowError for a places file that cannot be used, a damaged values file, or a script started with no module folder."""
    flow = current_flow(environ)
    try:
        default = read_default_flow(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error
    return flow_in_effect(flow, default)


def keep_flow(environ: Mapping[str, str], flow: str) -> None:
    """Keep a flow as the session's flow, raising SessionFlowError when the session's values cannot be found or written."""
    session_id = session_id_of(environ)
    if session_id is None:
        raise SessionFlowError("no session: run the script in a session, where the session's identifier is set")
    sessions_folder = _sessions_folder_of(environ)
    if sessions_folder is None:
        raise SessionFlowError(f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        set_value(sessions_folder, session_id, FLOW_VALUE_NAME, flow)
    except (OSError, DamagedValuesError) as error:
        raise FlowWriteError(f"the flow could not be kept: {error}") from error


def flow_line(flow: str, is_default_flow: bool = False) -> str:
    """Give the line that names the session's flow: a flow, marked when it is the default flow, or no flow selected."""
    if not flow:
        return NOTHING_SELECTED_LINE
    return (DEFAULT_FLOW_LINE if is_default_flow else FLOW_LINE).format(flow=flow)
