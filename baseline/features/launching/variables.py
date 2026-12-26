"""The variables of a session that launching sets, by name, for the agent and every script it starts, and the envs of a profile that a script receives beside them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Tuple

from baseline.features.profiles.env_file import EnvValue
from lib.documents.value_text import value_text
from lib.names.names import VARIABLE_NAME_PATTERN
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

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

# The names, joined by commas, of the envs that a script's start set from an env file, so that resolving inside the script reads none of them as a value of the machine.
FILE_ENVS_VARIABLE = "ENGINE_FILE_ENVS"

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
    FILE_ENVS_VARIABLE,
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


def env_variables(envs: Mapping[str, EnvValue]) -> Tuple[Dict[str, str], List[str]]:
    """Give the envs of a profile that a script receives, each as text, and a line for each one it skips: a name that is no variable's name, a value with a null character, or the name of a variable of the machine or of a session. Names are compared without case, as Windows reads them."""
    taken = {*MACHINE_VARIABLES, *(name.upper() for name in SESSION_VARIABLES)}
    kept: Dict[str, str] = {}
    lines: List[str] = []
    for name, stated in envs.items():
        value = value_text(stated)
        if VARIABLE_NAME_PATTERN.match(name) is None:
            lines.append(f"env {name!r} is no variable's name (letters, digits, and underscores, not starting with a digit), so it is not set")
        elif name.upper() in taken:
            lines.append(f"env {name} has the name of a variable of the machine or of the session, so it is not set")
        elif "\0" in value:
            lines.append(f"env {name} holds a null character, which no variable can hold, so it is not set")
        else:
            kept[name] = value
    return kept, lines


def environment_name(name: str) -> str:
    """Give the name of a variable as the process's environment lists it: in capitals on Windows, which reads names without regard to case, and as it is elsewhere."""
    return name.upper() if os.name == "nt" else name


def recorded_file_envs(environ: Mapping[str, str]) -> FrozenSet[str]:
    """Give the names of the envs that an environment holds from an env file."""
    return frozenset(filter(None, environ.get(FILE_ENVS_VARIABLE, "").split(",")))


def record_file_envs(environment: Dict[str, str], names: Iterable[str]) -> None:
    """Note in an environment that the envs named are set from an env file, beside those noted before."""
    recorded = recorded_file_envs(environment).union(names)
    if recorded:
        environment[FILE_ENVS_VARIABLE] = ",".join(sorted(recorded))


def session_environment(environ: Mapping[str, str], variables: Mapping[str, str]) -> Dict[str, str]:
    """Give a copy of an environment without any variable of an earlier session, or any env that one set from an env file, with the given variables set."""
    from_files = {environment_name(name) for name in recorded_file_envs(environ)}
    environment = {name: value for name, value in environ.items() if name not in SESSION_VARIABLES and environment_name(name) not in from_files}
    environment.update(variables)
    return environment
