"""The session that the scripts of this module read: the places file of the session's wired folder, the profile it names with its loaded modules, the settings in effect of the script's own entry, and the module that an audit is asked about."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from baseline.file_names import MODULE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.machine import home_folder_of, machine_platform
from baseline.launching.variables import BRAND_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.profiles.resolve import LoadedModule, ResolvedProfile
from baseline.scripts.script_session import ScriptSessionError, resolve_script_profile, script_engine_root, script_module_settings, script_profile
from baseline.wired_folder.places import Places, PlacesError, read_places
from lib.audits.runner_settings import module_defaults
from lib.files.files import read_json_object
from lib.names.names import path_key, same_folder

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ModuleSession:
    """A session as its places file names it: the places, the resolved profile, the home folder, and the session's brand (empty when the environment names none)."""

    places: Places
    resolved: ResolvedProfile
    home_folder: str
    brand: str = ""


@dataclass(frozen=True)
class AuditTarget:
    """A module to audit: its folder, with links followed, and its module key."""

    folder: Path
    key: str


# CONSTANTS ---------------------------------------------------------------- #

# This module's own folder, whose `module.json` holds its defaults.
OWN_MODULE_FOLDER = Path(__file__).resolve().parents[2]

# HELPERS ---------------------------------------------------------------- #


def declared_object(folder: Path) -> dict:
    """Read the `module.json` of a folder, giving an empty object when it cannot be read."""
    try:
        return read_json_object(Path(folder) / MODULE_FILE_NAME)
    except (OSError, ValueError):
        return {}


# CORE - SESSION ---------------------------------------------------------------- #


def read_session(environ: Mapping[str, str]) -> Tuple[Optional[ModuleSession], str]:
    """Read the session of the session's wired folder, giving the session or None and why none could be read."""
    wired = environ.get(WIRED_FOLDER_VARIABLE)
    if not wired:
        return None, f"no wired folder is known: run the script in a session, where {WIRED_FOLDER_VARIABLE} is set"
    try:
        places = read_places(Path(wired))
        resolved = resolve_script_profile(environ, places.engine_root, Issues(), places.profile_folder, places.project_profile_folder)
    except (PlacesError, ScriptSessionError) as error:
        return None, str(error)
    home_folder = str(home_folder_of(environ, machine_platform(platform.system())))
    return ModuleSession(places, resolved, home_folder, environ.get(BRAND_VARIABLE, "")), ""


def engine_root_of(session: Optional[ModuleSession], environ: Mapping[str, str]) -> Path:
    """Give the engine's root: the session's, else the one the environment names, else the one this script runs in."""
    if session is not None:
        return Path(session.places.engine_root)
    return Path(script_engine_root(environ))


def loaded_module_at(session: ModuleSession, folder: Path) -> Optional[LoadedModule]:
    """Give the loaded module whose folder is the folder given, or None."""
    return next((module for module in session.resolved.modules if same_folder(module.folder, str(folder))), None)


def own_module_key(session: ModuleSession) -> Optional[str]:
    """Give the module key under which the session's profile loads this module, found by its folder, for a script that the runner does not start, or None when the profile does not load it."""
    loaded = loaded_module_at(session, OWN_MODULE_FOLDER)
    return loaded.key if loaded is not None else None


def own_entry(environ: Mapping[str, str]) -> Optional[LoadedModule]:
    """Give the script's own module as the session's profile loads it, with its settings in effect, or None when the script runs in no session or for a module that the profile does not load."""
    try:
        module = script_module_settings(script_profile(environ), environ, environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None)
    except ScriptSessionError:
        return None
    return module


def default_settings() -> Dict[str, object]:
    """Give this module's defaults, the options of its own `module.json`."""
    return module_defaults(OWN_MODULE_FOLDER / MODULE_FILE_NAME)[0]


def own_settings(environ: Mapping[str, str]) -> Dict[str, object]:
    """Give the settings in effect of the script's own entry, or this module's defaults when the script runs in no session or under no module key."""
    loaded = own_entry(environ)
    return dict(loaded.settings) if loaded is not None else default_settings()


def module_folders(session: Optional[ModuleSession]) -> List[Tuple[str, Path]]:
    """List each loaded module of the session as its module key and its folder, in load order."""
    return [(module.key, Path(module.folder)) for module in session.resolved.modules] if session is not None else []


# CORE - COMMAND LINE ---------------------------------------------------------------- #


def unknown_module_problem(argument: str, session_problem: str) -> str:
    """Say that an argument names no module folder, with why the session could not be read when it could not."""
    return f"{argument} is no folder that holds a {MODULE_FILE_NAME}" + (f" ({session_problem})" if session_problem else "")


# CORE - TARGET ---------------------------------------------------------------- #


def module_folder_of(file: Path) -> Optional[Path]:
    """Give the folder of the module that holds a file: the nearest folder above it with a `module.json`."""
    return next((folder for folder in Path(file).parents if (folder / MODULE_FILE_NAME).is_file()), None)



def resolve_target(argument: str) -> Optional[AuditTarget]:
    """Give the module whose folder an argument names, from the current folder when it is relative, with its module key, or None when the folder holds no module.json."""
    folder = Path(os.path.abspath(argument))
    if not (folder / MODULE_FILE_NAME).is_file():
        return None
    return AuditTarget(folder.resolve(), path_key(folder))
