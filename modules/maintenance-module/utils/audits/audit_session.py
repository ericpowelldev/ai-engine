"""The session that the scripts of this module read: the places file of a wired folder, the profile it names with its loaded modules, the settings in effect of the script's own entry, and the module that an audit is asked about."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.launching.path_entry import home_folder_of, machine_platform
from baseline.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.profiles.resolve import LoadedModule, ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.scripts.script_session import ScriptSessionError, entry_settings, script_profile
from baseline.wired_folder.places import Places, PlacesError, read_places
from lib.files.files import read_json_object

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
    """A module to audit: its folder, with links followed, and its name."""

    folder: Path
    name: str


# CONSTANTS ---------------------------------------------------------------- #

# This module's own folder, whose `module.json` holds its defaults.
OWN_MODULE_FOLDER = Path(__file__).resolve().parents[2]

# HELPERS ---------------------------------------------------------------- #


def _same_folder(first: str, second: str) -> bool:
    """Tell whether two paths name the same folder once links are followed."""
    return os.path.realpath(first) == os.path.realpath(second)


def declared_object(folder: Path) -> dict:
    """Read the `module.json` of a folder, giving an empty object when it cannot be read."""
    try:
        return read_json_object(Path(folder) / MODULE_FILE_NAME)
    except (OSError, ValueError):
        return {}


# CORE - SESSION ---------------------------------------------------------------- #


def read_session(given_wired: Optional[str], environ: Mapping[str, str]) -> Tuple[Optional[ModuleSession], str]:
    """Read the session of the wired folder given, else of the session's wired folder, giving the session or None and why none could be read."""
    wired = given_wired or environ.get(WIRED_FOLDER_VARIABLE)
    if not wired:
        return None, f"no wired folder is known: give --wired, or run the script in a session, where {WIRED_FOLDER_VARIABLE} is set"
    home_folder = home_folder_of(environ, machine_platform(platform.system()))
    if home_folder is None:
        return None, "the home folder is not known"
    try:
        places = read_places(Path(wired))
        resolved = resolve_profile_folder(places.profile_folder, places.project_profile_folder, places.engine_root, home_folder, Issues())
    except (PlacesError, ProfileFolderError) as error:
        return None, str(error)
    return ModuleSession(places, resolved, home_folder, environ.get(BRAND_VARIABLE, "")), ""


def engine_root_of(session: Optional[ModuleSession], environ: Mapping[str, str]) -> Path:
    """Give the engine's root: the session's, else the one the environment names, else the one this script runs in."""
    if session is not None:
        return Path(session.places.engine_root)
    return Path(environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT)


def loaded_module_at(session: ModuleSession, folder: Path) -> Optional[LoadedModule]:
    """Give the loaded module whose folder is the folder given, or None."""
    return next((module for module in session.resolved.modules if _same_folder(module.folder, str(folder))), None)


def own_entry_name(session: ModuleSession) -> Optional[str]:
    """Give the entry name under which the session's profile loads this module, found by its folder, for a script that `run.sh run` does not start, or None when the profile does not load it."""
    loaded = loaded_module_at(session, OWN_MODULE_FOLDER)
    return loaded.name if loaded is not None else None


def own_entry(environ: Mapping[str, str]) -> Optional[LoadedModule]:
    """Give the script's own entry as the session's profile loads it, with its settings in effect, or None when the script runs in no session or under no entry name that the profile loads."""
    try:
        module, _resolved = entry_settings(script_profile(environ), environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None)
    except ScriptSessionError:
        return None
    return module


def default_settings() -> Dict[str, object]:
    """Give this module's defaults, the options of its own `module.json`."""
    options = declared_object(OWN_MODULE_FOLDER).get("options")
    return dict(options) if isinstance(options, dict) else {}


def own_settings(environ: Mapping[str, str]) -> Dict[str, object]:
    """Give the settings in effect of the script's own entry, or this module's defaults when the script runs in no session or under no entry name."""
    loaded = own_entry(environ)
    return dict(loaded.settings) if loaded is not None else default_settings()


def module_folders(session: Optional[ModuleSession]) -> List[Tuple[str, Path]]:
    """List each loaded module of the session as its entry name and its folder, in load order."""
    return [(module.name, Path(module.folder)) for module in session.resolved.modules] if session is not None else []


# CORE - COMMAND LINE ---------------------------------------------------------------- #


def add_wired_option(parser: argparse.ArgumentParser) -> None:
    """Add the option that names the wired folder of the session, in place of the session's own."""
    parser.add_argument("--wired", help="the wired folder whose places file names the session, in place of the session's")


def unknown_module_problem(argument: str, session_problem: str) -> str:
    """Say that an argument names no module, with why the session could not be read when it could not."""
    return f"{argument} is no folder of a module and no entry name of a loaded module" + (f" ({session_problem})" if session_problem else "")


# CORE - TARGET ---------------------------------------------------------------- #


def module_folder_of(file: Path) -> Optional[Path]:
    """Give the folder of the module that holds a file: the nearest folder above it with a `module.json`."""
    return next((folder for folder in Path(file).parents if (folder / MODULE_FILE_NAME).is_file()), None)



def resolve_target(argument: str, session: Optional[ModuleSession]) -> Optional[AuditTarget]:
    """Give the module an argument names: a folder with a `module.json`, or the entry name of a module the session loads. None when it names neither."""
    folder = Path(argument)
    if (folder / MODULE_FILE_NAME).is_file():
        folder = folder.resolve()
        loaded = loaded_module_at(session, folder) if session is not None else None
        if loaded is not None:
            return AuditTarget(folder, loaded.name)
        name = declared_object(folder).get("name")
        return AuditTarget(folder, name if isinstance(name, str) and name else folder.name)
    if session is None:
        return None
    loaded = next((module for module in session.resolved.modules if module.name == argument), None)
    return AuditTarget(Path(loaded.folder).resolve(), loaded.name) if loaded is not None else None
