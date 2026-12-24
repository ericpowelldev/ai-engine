"""The flow of a session: the session value `flow`, the option that names a starting flow, and which of the two is in effect."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Tuple

from lib.sessions.values import read_values

# CONSTANTS ---------------------------------------------------------------- #

# The session value that names the flow a session follows, and the option of a module that names the flow that a session starts in when it has chosen none.
FLOW_VALUE_NAME = "flow"
STARTING_FLOW_OPTION = "starting_flow"
# The content-type whose module handles flows.
FLOWS_CONTENT_TYPE = "flows"
# The default flow, which is working in no special flow. It is selected or set as the starting flow like any flow, and no flow folder may have its name.
DEFAULT_FLOW = "default"

# CORE - SESSION FLOW ---------------------------------------------------------------- #


def session_flow(sessions_folder: Path, session_id: str) -> str:
    """Give the session's flow, empty when it keeps none. Raises ValueError for an identifier that is not safe as a folder name or a damaged values file."""
    return read_values(sessions_folder, session_id).get(FLOW_VALUE_NAME, "")


def flow_in_effect(session_flow: str, starting_flow: str) -> Tuple[str, bool]:
    """Give the flow that applies and whether it is the starting flow: the session's choice when it has one, else the starting flow."""
    if session_flow:
        return session_flow, False
    return starting_flow, True
