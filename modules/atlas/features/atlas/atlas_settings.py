"""The settings of an atlas: the profile that the atlas script runs under, this module's folder, the options in effect for an atlas with its own profile laid over, and finding an atlas's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from baseline.features.entry.script_session import ScriptProfile, ScriptSessionError, script_module_settings, script_profile
from baseline.file_names import PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from lib.forms.handed import text_of

from .atlas_map import records_of

# TYPES ---------------------------------------------------------------- #


class Refusal(Exception):
    """A request that cannot be done, with the message that says why."""


@dataclass
class Settings:
    """The options in effect of this module, with its folder."""

    module_folder: str
    project: str
    statuses: List[str]
    records: Dict[str, dict]


# HELPERS ---------------------------------------------------------------- #


def _statuses_of(value: object) -> List[str]:
    """Give the option `statuses` as a list, or refuse when it is not a list of texts with at least one."""
    if not isinstance(value, (list, tuple)) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise Refusal("the option statuses must be a list of at least one text")
    return list(value)


# CORE - SETTINGS ---------------------------------------------------------------- #


def script_places(environ: Mapping[str, str]) -> ScriptProfile:
    """Give the profile that the script runs under, with its module's folder, refusing when the session cannot give it."""
    try:
        return script_profile(environ)
    except ScriptSessionError as error:
        raise Refusal(str(error)) from error


def project_profile_folder_of(folder: Path) -> Path:
    """Give the folder of the profile of a project or an atlas."""
    return Path(folder) / PROJECT_PROFILE_FOLDER_NAME


def read_settings(places: ScriptProfile, atlas_folder: Optional[Path] = None, environ: Optional[Mapping[str, str]] = None) -> Settings:
    """Read the options in effect of this module's entry: from the profile alone, or with the profile of an atlas laid over it. The environment is the process's when none is given."""
    project = str(project_profile_folder_of(atlas_folder)) if atlas_folder is not None else None
    try:
        module = script_module_settings(places, os.environ if environ is None else environ, project)
    except ScriptSessionError as error:
        raise Refusal(str(error)) from error
    options = module.settings
    return Settings(
        module_folder=module.folder,
        project=text_of(options, "project"),
        statuses=_statuses_of(options.get("statuses")),
        records=records_of(options.get("records")),
    )


def is_atlas_folder(folder: Path, places: ScriptProfile) -> bool:
    """Tell whether a folder is an atlas: with its profile laid over the script's own, that profile is what sets this module's option `project`."""
    profile = project_profile_folder_of(folder)
    profile_file = os.path.abspath(profile / PROFILE_FILE_NAME)
    if not os.path.isfile(profile_file):
        return False
    try:
        module = script_module_settings(places, os.environ, str(profile))
    except ScriptSessionError:
        return False
    project = module.settings.get("project")
    return isinstance(project, str) and bool(project.strip()) and module.setting_sources.get("project") == profile_file


def find_atlas_folder(given: Optional[str], places: ScriptProfile, working_folder: Path) -> Path:
    """Give the folder that `--atlas` names, else the working folder, refusing either when it is not an atlas."""
    if given:
        folder = Path(given).resolve()
        if not is_atlas_folder(folder, places):
            raise Refusal(f"{folder} is not an atlas: its profile names no project for {places.module_folder}")
        return folder
    folder = working_folder.resolve()
    if not is_atlas_folder(folder, places):
        raise Refusal(f"the working folder {folder} is not an atlas, and no --atlas was given")
    return folder
