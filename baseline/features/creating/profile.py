"""Create a profile from the template in a folder, then make it ready to launch: known, wired for each brand, and with its launchers. Also write the profile folder of a project, which gets no launcher."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Mapping, Optional

from baseline.features.creating.module import folder_problem, remove_written
from baseline.features.launching.machine import Machine
from baseline.features.launching.ready import ReadyProfile, ready_profile
from baseline.features.profiles.profile_file import in_profile_order, path_text
from baseline.file_names import (
    PROFILE_CONFIGURATION_KEY,
    PROFILE_DESCRIPTION_KEY,
    PROFILE_EXTENDS_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    PROFILE_NAME_KEY,
    PROJECT_PROFILE_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
)
from lib.files.files import read_json_object, render_json_object, write_whole
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass
class CreatedProfile:
    """What creating a profile did: the problems that refused it (then nothing was written), and what making it ready did."""

    problems: List[str] = field(default_factory=list)
    ready: Optional[ReadyProfile] = None


# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_PARTS = (TEMPLATES_FOLDER_NAME, "profile")

# HELPERS ---------------------------------------------------------------- #


def _name_problems(name: str) -> List[str]:
    """Say why a profile cannot have a name: a form that cannot be the second word of its launchers."""
    if not is_valid_path_name(name):
        return [f"the name {name!r} must be lowercase letters and digits joined by single hyphens"]
    return []


def _extends_problem(extends: Optional[Path]) -> Optional[str]:
    """Say why a folder cannot be extended: it holds no profile file."""
    if extends is not None and not (extends / PROFILE_FILE_NAME).is_file():
        return f"{extends} has no {PROFILE_FILE_NAME}, so it is no profile to extend"
    return None


def _render_profile_file(engine_root: Path, name: str, description: Optional[str], extends: Optional[str]) -> str:
    """Render the template's `profile.json` with the name set, and the description and the extended profile when given."""
    profile = read_json_object(engine_root.joinpath(*TEMPLATE_PARTS, PROFILE_FILE_NAME))
    profile[PROFILE_NAME_KEY] = name
    if description is not None:
        profile[PROFILE_DESCRIPTION_KEY] = description
    if extends is not None:
        profile[PROFILE_EXTENDS_KEY] = extends
    return render_json_object(in_profile_order(profile))


def _write_profile(engine_root: Path, folder: Path, profile_text: str) -> None:
    """Copy the template's files into the folder and write `profile.json`."""
    shutil.copytree(engine_root.joinpath(*TEMPLATE_PARTS), folder, dirs_exist_ok=True)
    write_whole(folder / PROFILE_FILE_NAME, profile_text)


# CORE - PROJECT PROFILE ---------------------------------------------------------------- #


def create_project_profile(
    project_folder: Path,
    name: str,
    description: str,
    *,
    modules: Optional[Dict[str, str]] = None,
    load_order: Optional[List[str]] = None,
    configuration: Optional[Dict[str, dict]] = None,
) -> Path:
    """Write the profile folder of a project, `.profile/`: its `profile.json` with the name, the description, and each other part that is given. Nothing is wired and no launcher is made. Gives the profile folder, and raises OSError when a file cannot be written."""
    profile_folder = Path(project_folder) / PROJECT_PROFILE_FOLDER_NAME
    given = {PROFILE_MODULES_KEY: modules, PROFILE_LOAD_ORDER_KEY: load_order, PROFILE_CONFIGURATION_KEY: configuration}
    parts = {PROFILE_NAME_KEY: name, PROFILE_DESCRIPTION_KEY: description, **{key: part for key, part in given.items() if part}}
    write_whole(profile_folder / PROFILE_FILE_NAME, render_json_object(parts))
    return profile_folder


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def create_profile(
    folder: str,
    *,
    engine_root: Path,
    machine: Machine,
    environ: Mapping[str, str],
    name: str,
    description: Optional[str] = None,
    extends: Optional[str] = None,
) -> CreatedProfile:
    """Create a profile in a folder with the name given, with the description when given, add it to the known profiles, wire it for each of its brands, and write its launchers. Problems found before anything is written come back as texts."""
    result = CreatedProfile()
    engine_root = Path(engine_root)
    target = Path(os.path.abspath(folder))
    extends_folder = Path(os.path.abspath(extends)) if extends is not None else None
    target_problem = folder_problem(target)
    extends_problem = _extends_problem(extends_folder)
    result.problems += [problem for problem in (target_problem, extends_problem) if problem]
    result.problems += _name_problems(name)
    if result.problems:
        return result

    existed = target.exists()
    extends_text = path_text(str(extends_folder), str(target), str(engine_root)) if extends_folder is not None else None
    try:
        _write_profile(engine_root, target, _render_profile_file(engine_root, name, description, extends_text))
    except (OSError, ValueError) as error:
        remove_written(target, existed)
        result.problems.append(f"cannot create the profile: {error}")
        return result
    result.ready = ready_profile(str(target), engine_root=engine_root, machine=machine, environ=environ)
    return result
