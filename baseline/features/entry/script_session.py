"""What the engine's scripts share in reading their session: the places file of the session's wired folder, the session's sessions folder, the profile of the run, the script's own module folder, the module key that finds its data folder, its module's folder in the wired folder, its module's settings in effect, and the checked limits of a group.

A script reads its own module's folder only through `script_module_folder`, and its key only through `script_module_key`: `engine.py run` sets the folder for each script it starts, so a module never finds itself by a name.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

from baseline.file_names import ENGINE_ROOT
from baseline.features.entry.script_output import say
from baseline.features.issues.issues import Issues
from baseline.features.launching.machine import home_folder_of, machine_platform
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.features.wired_folder.places import Places, PlacesError, read_places
from lib.names.names import path_key
from lib.options.limits import check_limits
from lib.options.settings_file import OptionCheck

# TYPES ---------------------------------------------------------------- #


class ScriptSessionError(Exception):
    """The session of a script cannot be used, with the reason as its message."""


@dataclass(frozen=True)
class ScriptProfile:
    """The profile that a script runs under: the engine's root, the home folder, the profile's folder, and the script's own module folder."""

    engine_root: str
    home_folder: str
    profile_folder: str
    module_folder: str


# CORE - SCRIPT SESSION ---------------------------------------------------------------- #


def session_places(environ: Mapping[str, str]) -> Places:
    """Read the places file of the session's wired folder, raising ScriptSessionError when no wired folder is known or its places file is unusable."""
    wired_folder = environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        raise ScriptSessionError(f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        return read_places(Path(wired_folder))
    except PlacesError as error:
        raise ScriptSessionError(str(error)) from error


def script_sessions_folder(environ: Mapping[str, str]) -> Path:
    """Give the sessions folder that the places file of the session's wired folder names, raising ScriptSessionError when there is no wired folder or no usable places file."""
    return Path(session_places(environ).sessions_folder)


def run_profile_folders(environ: Mapping[str, str], given_profile: Optional[str] = None, given_project: Optional[str] = None) -> Tuple[str, Optional[str]]:
    """Give the folder of the run's profile and of the project's profile laid over it, as absolute paths: the ones given, else the session's, raising ScriptSessionError when no profile is known."""
    if given_profile:
        return os.path.abspath(given_profile), os.path.abspath(given_project) if given_project else None
    if not environ.get(PROFILE_FOLDER_VARIABLE):
        raise ScriptSessionError(f"no profile: give --profile, or run the script in a session, where {PROFILE_FOLDER_VARIABLE} is set")
    project = given_project or environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None
    return os.path.abspath(environ[PROFILE_FOLDER_VARIABLE]), os.path.abspath(project) if project else None


# CORE - SCRIPT MODULE ---------------------------------------------------------------- #


def script_module_folder(environ: Mapping[str, str]) -> str:
    """Give the real folder of the module whose script runs, raising ScriptSessionError when the script was not started through `engine.py run`."""
    module_folder = environ.get(MODULE_FOLDER_VARIABLE, "")
    if not module_folder:
        raise ScriptSessionError(f"no module folder: start the script with engine.py run, which sets {MODULE_FOLDER_VARIABLE}")
    return module_folder


def script_module_key(environ: Mapping[str, str]) -> str:
    """Give the module key of the module whose script runs, the key made from its folder's path, by which the places find its data folder, raising ScriptSessionError when the script was not started through `engine.py run`."""
    return path_key(script_module_folder(environ))


def script_wired_module_folder(environ: Mapping[str, str]) -> Path:
    """Give the folder of the script's own module in the session's wired folder, raising ScriptSessionError when there is no wired folder or usable places file, or the places list no such module."""
    places = session_places(environ)
    try:
        return Path(environ[WIRED_FOLDER_VARIABLE]) / places.wired_module_folder(script_module_key(environ))
    except PlacesError as error:
        raise ScriptSessionError(str(error)) from error


def script_engine_root(environ: Mapping[str, str], given: Optional[str] = None) -> str:
    """Give the engine's root a script works on: the one given, else the session's, else the engine that runs the script."""
    return given or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT


def script_profile(environ: Mapping[str, str]) -> ScriptProfile:
    """Give the profile that the script runs under: the session's engine root, else this engine's, the home folder, the session's profile, and the script's module folder, raising ScriptSessionError when any of the last three is unknown."""
    profile_folder = environ.get(PROFILE_FOLDER_VARIABLE)
    if not profile_folder:
        raise ScriptSessionError(f"no profile: start the script with engine.py run --profile <folder>, or in a session, where {PROFILE_FOLDER_VARIABLE} is set")
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise ScriptSessionError("the home folder is not known")
    return ScriptProfile(script_engine_root(environ), home_folder, profile_folder, script_module_folder(environ))


def resolve_script_profile(
    environ: Mapping[str, str],
    engine_root: str,
    issues: Issues,
    given_profile: Optional[str] = None,
    given_project: Optional[str] = None,
) -> ResolvedProfile:
    """Resolve the profile of the run (the ones given, else the session's) under the engine's root, raising ScriptSessionError when no profile is known, the home folder is unknown, or the profile cannot be resolved."""
    profile_folder, project_folder = run_profile_folders(environ, given_profile, given_project)
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise ScriptSessionError("the home folder is not known")
    try:
        return resolve_profile_folder(profile_folder, project_folder, engine_root, home_folder, issues, environ=environ)
    except ProfileFolderError as error:
        raise ScriptSessionError(str(error)) from error


def script_limits(resolved: ResolvedProfile, script_name: str, group: str, checks: Mapping[str, OptionCheck]) -> Dict[str, Any]:
    """Give a script the checked limits of one group of a resolved profile, as `check_limits` does, saying each problem on standard error under the script's name."""
    checked = check_limits(resolved.limits, resolved.limit_defaults, group, checks)
    for problem in checked.problems:
        say(script_name, problem)
    return checked.values


def script_module_settings(profile: ScriptProfile, environ: Mapping[str, str], project_folder: Optional[str] = None) -> LoadedModule:
    """Resolve the profile, with the project's profile given laid over it, and give the script's own loaded module with its settings in effect, raising ScriptSessionError when the profile cannot be resolved or does not load the script's module."""
    try:
        resolved = resolve_profile_folder(profile.profile_folder, project_folder, profile.engine_root, profile.home_folder, Issues(), environ=environ)
    except ProfileFolderError as error:
        raise ScriptSessionError(str(error)) from error
    key = path_key(profile.module_folder)
    for module in resolved.modules:
        if module.key == key:
            return module
    raise ScriptSessionError(f"the profile {profile.profile_folder} loads no module at {profile.module_folder}")
