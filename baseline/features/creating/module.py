"""Create a module from the template, and optionally name it in a profile, at the end of its load order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Mapping, Optional

from baseline.features.creating.profile_modules import read_profile_for_module, with_module
from baseline.features.modules.declaration import MODULE_FIELDS
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.profiles.profile_file import path_text
from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME, PROFILE_FILE_NAME, TEMPLATES_FOLDER_NAME
from lib.files.files import read_json_object, remove_folder, render_json_object, write_whole
from lib.names.names import is_inside
from lib.names.system_paths import is_link

# TYPES ---------------------------------------------------------------- #


@dataclass
class CreatedModule:
    """What creating a module did: the problems that refused it (then nothing was written), and the short name that a profile got for it, or an empty text."""

    problems: List[str] = field(default_factory=list)
    short_name: str = ""


# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_PARTS = (TEMPLATES_FOLDER_NAME, "module")

# HELPERS ---------------------------------------------------------------- #


def folder_problem(folder: Path) -> Optional[str]:
    """Say why a folder cannot hold a new profile or module: its parent is missing, or it exists and is not an empty folder."""
    if not folder.parent.is_dir():
        return f"the parent of {folder} does not exist"
    if is_link(folder) or (folder.exists() and not folder.is_dir()):
        return f"{folder} exists and is not a folder"
    if folder.exists() and any(folder.iterdir()):
        return f"{folder} is not empty"
    return None


def remove_written(folder: Path, existed: bool) -> None:
    """Take back a profile or module that was being written: the folder when it was new, else only its contents."""
    if not existed:
        remove_folder(folder, ignore_errors=True)
        return
    for child in folder.iterdir():
        if child.is_dir() and not is_link(child):
            remove_folder(child, ignore_errors=True)
        else:
            child.unlink()


def _render_module_file(engine_root: Path, name: str, engine_version: str) -> str:
    """Render the template's `module.json` with the name and the engine version set, which is empty for a module inside the engine, its fields in their order and without the empty ones."""
    module = {**read_json_object(engine_root.joinpath(*TEMPLATE_PARTS, MODULE_FILE_NAME)), "name": name, "engine_version": engine_version}
    return render_json_object({key: module[key] for key in MODULE_FIELDS if module.get(key)})


def _write_module(engine_root: Path, folder: Path, module_text: str) -> None:
    """Copy the template into the folder, its starting folders included, and write `module.json`."""
    shutil.copytree(engine_root.joinpath(*TEMPLATE_PARTS), folder, dirs_exist_ok=True)
    write_whole(folder / MODULE_FILE_NAME, module_text)


# CORE - MODULE CREATION ---------------------------------------------------------------- #


def create_module(
    folder: str,
    name: str,
    profile_folder: Optional[str] = None,
    engine_root: str = ENGINE_ROOT,
    *,
    home_folder: str,
    environ: Optional[Mapping[str, str]] = None,
) -> CreatedModule:
    """Create a module in a folder with the label given, and name it last in the load order of a profile when one is given, whose envs an environment fills, the process's own when none is given. Problems come back as texts with nothing written."""
    result = CreatedModule()
    root = Path(engine_root)
    target = Path(os.path.abspath(folder))
    profile = Path(os.path.abspath(profile_folder)) if profile_folder is not None else None
    target_problem = folder_problem(target)
    if target_problem:
        result.problems.append(target_problem)
    try:
        engine_version = "" if is_inside(target, root) else str(read_engine_version(str(root)))
    except ValueError as error:
        result.problems.append(str(error))
    if profile is not None:
        profile_data, short_name, problem = read_profile_for_module(profile, target, root, home_folder, os.environ if environ is None else environ)
        if problem:
            result.problems.append(problem)
    if result.problems:
        return result

    existed = target.exists()
    try:
        _write_module(root, target, _render_module_file(root, name, engine_version))
        if profile is not None:
            path = path_text(str(target), str(profile), str(root))
            write_whole(profile / PROFILE_FILE_NAME, render_json_object(with_module(profile_data, short_name, path)), keep_mode=True)
            result.short_name = short_name
    except (OSError, ValueError) as error:
        remove_written(target, existed)
        result.problems.append(f"cannot create the module: {error}")
    return result
