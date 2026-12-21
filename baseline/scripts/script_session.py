"""What the engine's scripts share in reading their session: the places file of the session's wired folder, the session's state folder, the profile of the run, the script's own entry name, and its module's settings in effect under that name.

A script reads its own entry name only through `script_entry_name`: `run.sh run` sets it for each script it starts, so a module never finds its entry by its own folder or by its own name.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.file_names import ENGINE_ROOT
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import ENGINE_ROOT_VARIABLE, ENTRY_NAME_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.wired_folder.places import Places, PlacesError, read_places

# TYPES ---------------------------------------------------------------- #


class ScriptSessionError(Exception):
    """The session of a script cannot be used, with the reason as its message."""


@dataclass(frozen=True)
class ScriptProfile:
    """The profile that a script runs under: the engine's root, the home folder, the profile's folder, and the script's own entry name."""

    engine_root: str
    home_folder: str
    profile_folder: str
    entry_name: str


# CORE - SCRIPT SESSION ---------------------------------------------------------------- #


def session_places(environ: Mapping[str, str], given_wired: Optional[str] = None) -> Places:
    """Read the places file of the wired folder given, else of the session's, raising ScriptSessionError when no wired folder is known or its places file is unusable."""
    wired_folder = given_wired or environ.get(WIRED_FOLDER_VARIABLE, "")
    if not wired_folder:
        raise ScriptSessionError(f"no wired folder: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set")
    try:
        return read_places(Path(wired_folder))
    except PlacesError as error:
        raise ScriptSessionError(str(error)) from error


def session_state_folder(environ: Mapping[str, str]) -> Path:
    """Give the state folder that the places file of the session's wired folder names, raising ScriptSessionError when there is no wired folder or no usable places file."""
    return Path(session_places(environ).state_folder)


def run_profile_folders(environ: Mapping[str, str], given_profile: Optional[str] = None, given_project: Optional[str] = None) -> Tuple[str, Optional[str]]:
    """Give the folder of the run's profile and of the project's profile laid over it, as absolute paths: the ones given, else the session's, raising ScriptSessionError when no profile is known."""
    if given_profile:
        return os.path.abspath(given_profile), os.path.abspath(given_project) if given_project else None
    if not environ.get(PROFILE_FOLDER_VARIABLE):
        raise ScriptSessionError(f"no profile: give --profile, or run the script in a session, where {PROFILE_FOLDER_VARIABLE} is set")
    project = given_project or environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None
    return os.path.abspath(environ[PROFILE_FOLDER_VARIABLE]), os.path.abspath(project) if project else None


# CORE - SCRIPT ENTRY ---------------------------------------------------------------- #


def script_entry_name(environ: Mapping[str, str]) -> str:
    """Give the entry name that the script was started under, raising ScriptSessionError when the script was not started through `run.sh run`."""
    entry_name = environ.get(ENTRY_NAME_VARIABLE, "")
    if not entry_name:
        raise ScriptSessionError(f"no entry name: start the script with run.sh run, which sets {ENTRY_NAME_VARIABLE}")
    return entry_name


def script_profile(environ: Mapping[str, str]) -> ScriptProfile:
    """Give the profile that the script runs under: the session's engine root, else this engine's, the home folder, the session's profile, and the script's entry name, raising ScriptSessionError when any of the last three is unknown."""
    profile_folder = environ.get(PROFILE_FOLDER_VARIABLE)
    if not profile_folder:
        raise ScriptSessionError(f"no profile: start the script with run.sh run --profile <folder>, or in a session, where {PROFILE_FOLDER_VARIABLE} is set")
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        raise ScriptSessionError("the home folder is not known")
    return ScriptProfile(environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT, home_folder, profile_folder, script_entry_name(environ))


def entry_settings(profile: ScriptProfile, project_folder: Optional[str] = None) -> Tuple[LoadedModule, ResolvedProfile]:
    """Resolve the profile, with the project's profile given laid over it, and give the loaded module of the script's entry with the resolved profile, raising ScriptSessionError when the profile cannot be resolved or loads no module under that entry name."""
    try:
        resolved = resolve_profile_folder(profile.profile_folder, project_folder, profile.engine_root, profile.home_folder, Issues())
    except ProfileFolderError as error:
        raise ScriptSessionError(str(error)) from error
    for module in resolved.modules:
        if module.name == profile.entry_name:
            return module, resolved
    raise ScriptSessionError(f"the profile {resolved.profile.name} loads no module with the entry name {profile.entry_name}")
