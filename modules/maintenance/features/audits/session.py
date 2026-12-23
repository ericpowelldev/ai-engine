"""The session that the scripts of this module run in: its places and its profile with the loaded modules, and this module's own settings under it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_module_settings, script_profile, session_places
from baseline.features.issues.issues import Issues
from baseline.features.launching.machine import home_folder_of, machine_platform
from baseline.features.launching.variables import BRAND_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.features.wired_folder.places import Places, PlacesError
from baseline.file_names import MODULE_FILE_NAME
from lib.options.options_table import option_rows
from lib.names.names import path_key

from .declared import declared_object, table_options

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class AuditSession:
    """A session as its places file names it: the places, the resolved profile, the home folder, and the session's brand (empty when the environment names none)."""

    places: Places
    resolved: ResolvedProfile
    home_folder: str
    brand: str = ""

    @property
    def module_folders(self) -> List[Tuple[str, Path]]:
        """List each loaded module as its key and its folder, in load order."""
        return [(module.key, Path(module.folder)) for module in self.resolved.modules]


# CONSTANTS ---------------------------------------------------------------- #

OWN_MODULE_FOLDER = Path(__file__).resolve().parents[2]

# CORE - SESSION ---------------------------------------------------------------- #


def read_session(environ: Mapping[str, str]) -> Tuple[Optional[AuditSession], str]:
    """Read the session of the environment's wired folder, giving it, or None and why it cannot be read."""
    try:
        places = session_places(environ)
        resolved = resolve_script_profile(environ, places.engine_root, Issues(), places.profile_folder, places.project_profile_folder)
    except ScriptSessionError as error:
        return None, str(error)
    home_folder = str(home_folder_of(environ, machine_platform(platform.system())))
    return AuditSession(places, resolved, home_folder, environ.get(BRAND_VARIABLE, "")), ""


def own_data_folder(places: Places) -> Path:
    """Give this module's data folder in the profile of a session, raising ScriptSessionError when the places give it none."""
    try:
        return places.data_folder(path_key(OWN_MODULE_FOLDER))
    except PlacesError as error:
        raise ScriptSessionError(str(error)) from error


def settings_and_sources(environ: Mapping[str, str]) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Give this module's settings as the session's profile loads it, else its defaults, with the file that each dotted path comes from."""
    try:
        loaded = script_module_settings(script_profile(environ), environ, environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None)
    except ScriptSessionError:
        defaults = table_options(declared_object(OWN_MODULE_FOLDER))
        return defaults, {name: MODULE_FILE_NAME for name, _value in option_rows(defaults)}
    return dict(loaded.settings), dict(loaded.setting_sources)


def own_settings(environ: Mapping[str, str]) -> Dict[str, Any]:
    """Give this module's settings as the session's profile loads it, else its defaults."""
    return settings_and_sources(environ)[0]
