"""The variables of a session that launching sets, by name, for the agent and every script it starts, and the envs of a profile that a script receives beside them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import Dict, List, Mapping, Optional, Tuple

from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

# The form of a variable's name: letters, digits, and underscores, not starting with a digit.
VARIABLE_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

# The machine's own variables, in capitals, which no env of a profile and no launch fact replaces.
MACHINE_VARIABLES = frozenset({"HOME", "PATH", "PYTHONPATH", "USERPROFILE"})

# The folder of the launched profile.
PROFILE_FOLDER_VARIABLE = "ENGINE_PROFILE_FOLDER"

# The folder of the project's profile laid over the launched one, unset when none is.
PROJECT_PROFILE_FOLDER_VARIABLE = "ENGINE_PROJECT_PROFILE_FOLDER"

# The wired folder that the session's agent reads.
WIRED_FOLDER_VARIABLE = "ENGINE_WIRED_FOLDER"

# The engine's root.
ENGINE_ROOT_VARIABLE = "ENGINE_ROOT"

# The brand of the session's agent.
BRAND_VARIABLE = "ENGINE_BRAND"

# The wired folder that a launcher wired and started the session's agent on, unset in a session that no launcher started. Only a launch sets it, so a script that states its wired folder leaves it as it is.
LAUNCHED_WIRED_FOLDER_VARIABLE = "ENGINE_LAUNCHED_WIRED_FOLDER"

# The real folder of the module whose script `engine.py run` starts, set for each script it starts and never by a launch.
MODULE_FOLDER_VARIABLE = "ENGINE_MODULE_FOLDER"

# Every variable of a session, so that a launch clears the ones an earlier session left before it sets its own. The session's identifier is set at the start of a session, never by a launch.
SESSION_VARIABLES = (
    PROFILE_FOLDER_VARIABLE,
    PROJECT_PROFILE_FOLDER_VARIABLE,
    WIRED_FOLDER_VARIABLE,
    ENGINE_ROOT_VARIABLE,
    BRAND_VARIABLE,
    LAUNCHED_WIRED_FOLDER_VARIABLE,
    MODULE_FOLDER_VARIABLE,
    SESSION_ID_VARIABLE,
)

# CORE - SESSION VARIABLES ---------------------------------------------------------------- #


def session_variables(profile_folder: str, project_profile_folder: Optional[str], wired_folder: str, engine_root: str, brand: str) -> Dict[str, str]:
    """Map each variable of a session that a wired folder sets to its value. The project's profile folder is left out when no project's profile is laid over."""
    variables = {
        PROFILE_FOLDER_VARIABLE: profile_folder,
        WIRED_FOLDER_VARIABLE: wired_folder,
        ENGINE_ROOT_VARIABLE: engine_root,
        BRAND_VARIABLE: brand,
    }
    if project_profile_folder is not None:
        variables[PROJECT_PROFILE_FOLDER_VARIABLE] = project_profile_folder
    return variables


def env_variables(envs: Mapping[str, str]) -> Tuple[Dict[str, str], List[str]]:
    """Give the envs of a profile that a script receives, as written, and a line for each one it skips: a name that is no variable's name, a value with a null character, or the name of a variable of the machine or of a session. Names are compared without case, as Windows reads them."""
    taken = {*MACHINE_VARIABLES, *(name.upper() for name in SESSION_VARIABLES)}
    kept: Dict[str, str] = {}
    lines: List[str] = []
    for name, value in envs.items():
        if VARIABLE_NAME_PATTERN.match(name) is None:
            lines.append(f"env {name!r} is no variable's name (letters, digits, and underscores, not starting with a digit), so it is not set")
        elif name.upper() in taken:
            lines.append(f"env {name} has the name of a variable of the machine or of the session, so it is not set")
        elif "\0" in value:
            lines.append(f"env {name} holds a null character, which no variable can hold, so it is not set")
        else:
            kept[name] = value
    return kept, lines


def session_environment(environ: Mapping[str, str], variables: Mapping[str, str]) -> Dict[str, str]:
    """Give a copy of an environment without any variable of an earlier session, with the given variables set."""
    environment = {name: value for name, value in environ.items() if name not in SESSION_VARIABLES}
    environment.update(variables)
    return environment
