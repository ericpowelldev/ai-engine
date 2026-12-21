"""The settings of an atlas: the profile that the atlas script runs under, this module's folder, the options in effect for an atlas with its own profile laid over, and finding an atlas's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from baseline.file_names import LOAD_ORDER_FILE_NAME, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME
from baseline.profiles.profile_file import resolve_path
from baseline.profiles.resolve import ResolvedProfile
from baseline.scripts.script_session import ScriptProfile, ScriptSessionError, entry_settings, script_profile
from lib.files.files import read_json_object
from lib.files.python_file import load_python_file
from lib.names.names import real_path

atlas_map = load_python_file(Path(__file__).resolve().parent / "atlas_map.py", once=True)
records_of = atlas_map.records_of

# TYPES ---------------------------------------------------------------- #


class Refusal(Exception):
    """A request that cannot be done, with the message that says why."""


@dataclass
class Settings:
    """The options in effect of this module, with its folder and the resolved profile they were read from."""

    module_folder: str
    project: str
    statuses: List[str]
    records: Dict[str, dict]
    resolved: ResolvedProfile


# HELPERS ---------------------------------------------------------------- #


def _statuses_of(value: object) -> List[str]:
    """Give the option `statuses` as a list, or refuse when it is not a list of texts with at least one."""
    if not isinstance(value, (list, tuple)) or not value or not all(isinstance(item, str) and item.strip() for item in value):
        raise Refusal("the option statuses must be a list of at least one text")
    return list(value)


def _text_option(options: Mapping, name: str) -> str:
    """Give an option that is a text, or an empty text when it is not one."""
    value = options.get(name)
    return value if isinstance(value, str) else ""


# CORE - SETTINGS ---------------------------------------------------------------- #


def script_places(environ: Mapping[str, str]) -> ScriptProfile:
    """Give the profile that the script runs under, with its entry name, refusing when the session cannot give it."""
    try:
        return script_profile(environ)
    except ScriptSessionError as error:
        raise Refusal(str(error)) from error


def project_profile_folder_of(folder: Path) -> Path:
    """Give the folder of the profile of a project or an atlas."""
    return Path(folder) / PROJECT_PROFILE_FOLDER_NAME


def read_settings(places: ScriptProfile, atlas_folder: Optional[Path] = None) -> Settings:
    """Read the options in effect of this module's entry: from the profile alone, or with the profile of an atlas laid over it."""
    project = str(project_profile_folder_of(atlas_folder)) if atlas_folder is not None else None
    try:
        module, resolved = entry_settings(places, project)
    except ScriptSessionError as error:
        raise Refusal(str(error)) from error
    options = module.settings
    return Settings(
        module_folder=module.folder,
        project=_text_option(options, "project"),
        statuses=_statuses_of(options.get("statuses")),
        records=records_of(options.get("records")),
        resolved=resolved,
    )


def is_atlas_folder(folder: Path, places: ScriptProfile, module_folder: str) -> bool:
    """Tell whether a folder is an atlas: its profile's load order has an entry for this module's folder whose options name a project."""
    profile = project_profile_folder_of(folder)
    if not (profile / PROFILE_FILE_NAME).is_file():
        return False
    try:
        entries = read_json_object(profile / LOAD_ORDER_FILE_NAME).get("modules")
    except (OSError, ValueError):
        return False
    own = real_path(module_folder)
    for entry in entries if isinstance(entries, list) else []:
        stated = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(stated, str) or not stated.strip():
            continue
        if real_path(resolve_path(stated.strip(), str(profile), places.home_folder, places.engine_root)) != own:
            continue
        options = entry.get("options")
        project = options.get("project") if isinstance(options, dict) else None
        if isinstance(project, str) and project.strip():
            return True
    return False


def find_atlas_folder(given: Optional[str], places: ScriptProfile, module_folder: str, working_folder: Path) -> Path:
    """Give the folder that `--atlas` names, else the nearest folder at or above the working folder that is an atlas, or refuse."""
    if given:
        folder = Path(given).resolve()
        if not is_atlas_folder(folder, places, module_folder):
            raise Refusal(f"{folder} is not an atlas: its profile names no project for {module_folder}")
        return folder
    working = working_folder.resolve()
    for folder in [working, *working.parents]:
        if is_atlas_folder(folder, places, module_folder):
            return folder
    raise Refusal("the working folder is not inside an atlas, and no --atlas was given")
