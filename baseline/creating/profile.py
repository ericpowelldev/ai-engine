"""Create a profile from the template in a folder, then make it ready to launch: known, wired for each brand, and with its launchers. Also write the profile folder of a project, which lists no brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.connectors.wiring_load import brand_problem
from baseline.creating.module import folder_problem, remove_written
from baseline.file_names import LOAD_ORDER_FILE_NAME, LOAD_ORDER_MODULES_KEY, PROFILE_FILE_NAME, PROJECT_PROFILE_FOLDER_NAME, TEMPLATES_FOLDER_NAME
from baseline.launching.machine import Machine
from baseline.launching.ready import ReadyProfile, ready_profile
from baseline.profiles.profile_file import path_text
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


def _brand_problems(brands: Sequence[str]) -> List[str]:
    """Say why the brands cannot be the profile's: none is given, or one is no brand's name."""
    if not brands:
        return ["give at least one brand"]
    return [problem for problem in (brand_problem(brand) for brand in brands) if problem]


def _extends_problem(extends: Optional[Path]) -> Optional[str]:
    """Say why a folder cannot be extended: it holds no profile file."""
    if extends is not None and not (extends / PROFILE_FILE_NAME).is_file():
        return f"{extends} has no {PROFILE_FILE_NAME}, so it is no profile to extend"
    return None


def _render_profile_file(engine_root: Path, name: str, brands: Sequence[str], description: Optional[str], extends: Optional[str]) -> str:
    """Render the template's `profile.json` with the name and the brands set, and the description and the extended profile when given."""
    profile = read_json_object(engine_root.joinpath(*TEMPLATE_PARTS, PROFILE_FILE_NAME))
    profile["name"] = name
    profile["brands"] = list(brands)
    if description is not None:
        profile["description"] = description
    if extends is not None:
        profile["extends"] = extends
    return render_json_object(profile)


def _write_profile(engine_root: Path, folder: Path, profile_text: str) -> None:
    """Copy the template's files into the folder and write `profile.json`."""
    shutil.copytree(engine_root.joinpath(*TEMPLATE_PARTS), folder, dirs_exist_ok=True)
    write_whole(folder / PROFILE_FILE_NAME, profile_text)


# CORE - PROJECT PROFILE ---------------------------------------------------------------- #


def create_project_profile(project_folder: Path, name: str, description: str, entries: Optional[List[dict]] = None) -> Path:
    """Write the profile folder of a project, `.profile/`: its `profile.json` with the name and the description and no brand, and its `load-order.json` with the entries when given. Nothing is wired and no launcher is made. Gives the profile folder, and raises OSError when a file cannot be written."""
    profile_folder = Path(project_folder) / PROJECT_PROFILE_FOLDER_NAME
    write_whole(profile_folder / PROFILE_FILE_NAME, render_json_object({"name": name, "description": description}))
    if entries:
        write_whole(profile_folder / LOAD_ORDER_FILE_NAME, render_json_object({LOAD_ORDER_MODULES_KEY: entries}))
    return profile_folder


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def create_profile(
    folder: str,
    brands: Sequence[str],
    *,
    engine_root: Path,
    machine: Machine,
    environ: Mapping[str, str],
    name: str,
    description: Optional[str] = None,
    extends: Optional[str] = None,
) -> CreatedProfile:
    """Create a profile in a folder with the name and the brands given, with the description when given, add it to the known profiles, wire each brand, and write its launchers. Problems found before anything is written come back as texts."""
    result = CreatedProfile()
    engine_root = Path(engine_root)
    target = Path(os.path.abspath(folder))
    brands = list(dict.fromkeys(brands))
    extends_folder = Path(os.path.abspath(extends)) if extends is not None else None
    target_problem = folder_problem(target)
    extends_problem = _extends_problem(extends_folder)
    result.problems += [problem for problem in (target_problem, extends_problem) if problem]
    result.problems += _name_problems(name) + _brand_problems(brands)
    if result.problems:
        return result

    existed = target.exists()
    extends_text = path_text(str(extends_folder), str(target), str(engine_root)) if extends_folder is not None else None
    try:
        _write_profile(engine_root, target, _render_profile_file(engine_root, name, brands, description, extends_text))
    except (OSError, ValueError) as error:
        remove_written(target, existed)
        result.problems.append(f"cannot create the profile: {error}")
        return result
    result.ready = ready_profile(str(target), engine_root=engine_root, machine=machine, environ=environ)
    return result
