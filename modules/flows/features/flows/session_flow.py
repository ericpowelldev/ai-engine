"""The flow of a session: a value of the session, kept in the session's folder of the sessions folder that the places file of the session's wired folder names, else the starting flow that the wiring kept."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.features.entry.script_session import ScriptSessionError, script_sessions_folder
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from lib.sessions.flow import DEFAULT_FLOW, FLOW_VALUE_NAME, flow_in_effect, session_flow
from lib.sessions.values import DamagedValuesError, session_id_of, set_value

from .flow_settings import read_selectable_flows, read_starting_flow

# TYPES ---------------------------------------------------------------- #


class SessionFlowError(Exception):
    """The session's flow cannot be read or kept, with the reason as its message."""


class FlowWriteError(SessionFlowError):
    """The session's values were found, and the flow could not be written in them."""


# CONSTANTS ---------------------------------------------------------------- #

FLOW_LINE = "Flow: {flow}"
STARTING_FLOW_LINE = "Flow: {flow}, the starting flow"

# HELPERS ---------------------------------------------------------------- #


def _sessions_folder_of(environ: Mapping[str, str]) -> Optional[Path]:
    """Give the sessions folder that the places file of the session's wired folder names, None when no wired folder is set, raising SessionFlowError for a places file that cannot be used."""
    if not environ.get(WIRED_FOLDER_VARIABLE):
        return None
    try:
        return script_sessions_folder(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error


def _check_selectable(environ: Mapping[str, str], flow: str) -> None:
    """Raise SessionFlowError, with the flows that can be selected, for a flow that is not one of them, or for a script started with no module folder."""
    try:
        selectable = read_selectable_flows(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error
    if flow not in selectable:
        raise SessionFlowError(f"no flow is named {flow!r}: select one of {', '.join(selectable)}")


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
    """Give the flow that applies and whether it is the starting flow: the session's flow when it has one, else the starting flow that the wiring kept. Raises SessionFlowError for a places file that cannot be used, a damaged values file, or a script started with no module folder."""
    flow = current_flow(environ)
    try:
        starting_flow = read_starting_flow(environ)
    except ScriptSessionError as error:
        raise SessionFlowError(str(error)) from error
    return flow_in_effect(flow, starting_flow)


def keep_flow(environ: Mapping[str, str], flow: str) -> None:
    """Keep a flow as the session's flow, raising SessionFlowError when the flow cannot be selected or the session's values cannot be found or written."""
    session_id = session_id_of(environ)
    if session_id is None:
        raise SessionFlowError("no session: run the script in a session, where the session's identifier is set")
    sessions_folder = _sessions_folder_of(environ)
    if sessions_folder is None:
        raise SessionFlowError(f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    _check_selectable(environ, flow)
    try:
        set_value(sessions_folder, session_id, FLOW_VALUE_NAME, flow)
    except (OSError, DamagedValuesError) as error:
        raise FlowWriteError(f"the flow could not be kept: {error}") from error


def flow_line(flow: str, is_starting_flow: bool = False) -> str:
    """Give the line that names the session's flow, marked when it is a starting flow other than the default flow."""
    return (STARTING_FLOW_LINE if is_starting_flow and flow != DEFAULT_FLOW else FLOW_LINE).format(flow=flow)
