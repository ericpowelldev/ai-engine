"""Create a module from the template, and optionally add it to the load order of a profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from baseline.file_names import ENGINE_ROOT, LOAD_ORDER_FILE_NAME, MODULE_FILE_NAME, TEMPLATES_FOLDER_NAME
from baseline.modules.engine_version import read_engine_version
from baseline.profiles.profile_file import path_text, resolve_path
from lib.files.files import NotAnObjectError, read_json_object, render_json_object, write_whole
from lib.names.names import real_path

# TYPES ---------------------------------------------------------------- #


@dataclass
class CreatedModule:
    """What creating a module did: the problems that refused it (then nothing was written), and the entry added to a load order, if any."""

    problems: List[str] = field(default_factory=list)
    entry: Optional[Dict[str, str]] = None


# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_PARTS = (TEMPLATES_FOLDER_NAME, "module")
FOLDERS_TO_CREATE = ("content", "procedures", os.path.join("wiring", "shared"))

# HELPERS ---------------------------------------------------------------- #


def folder_problem(folder: Path) -> Optional[str]:
    """Say why a folder cannot hold a new profile or module: its parent is missing, or it exists and is not an empty folder."""
    if not folder.parent.is_dir():
        return f"the parent of {folder} does not exist"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        return f"{folder} exists and is not a folder"
    if folder.exists() and any(folder.iterdir()):
        return f"{folder} is not empty"
    return None


def relative_path(folder: Path, base_folder: Path) -> str:
    """Write a folder relative to a base folder with forward slashes, or absolute when no relative path exists (as on another drive)."""
    try:
        return Path(os.path.relpath(folder, base_folder)).as_posix()
    except ValueError:
        return str(folder)


def remove_written(folder: Path, existed: bool) -> None:
    """Take back a profile or module that was being written: the folder when it was new, else only its contents."""
    if not existed:
        shutil.rmtree(folder, ignore_errors=True)
        return
    for child in folder.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child, ignore_errors=True)
        else:
            child.unlink()


def _read_load_order(load_order_file: Path, folder: Path, engine_root: Path) -> Tuple[Optional[dict], Optional[str]]:
    """Read the load order file (an empty one when it is missing), or give a problem when it is unusable or already has an entry whose path reaches the folder."""
    if not load_order_file.exists():
        return {"modules": []}, None
    try:
        data = read_json_object(load_order_file)
    except NotAnObjectError:
        return None, f"{load_order_file} does not hold an object"
    except (OSError, ValueError) as error:
        return None, f"cannot read {load_order_file}: {error}"
    modules = data.get("modules", [])
    if not isinstance(modules, list):
        return None, f"modules in {load_order_file} is not a list"
    stated = [item["path"] for item in modules if isinstance(item, dict) and isinstance(item.get("path"), str) and item["path"].strip()]
    reached = {real_path(resolve_path(text.strip(), str(load_order_file.parent), os.path.expanduser("~"), str(engine_root))) for text in stated}
    if real_path(folder) in reached:
        return None, f"{load_order_file} already has an entry for {folder}"
    return data, None


def _render_module_file(engine_root: Path, name: str, engine_version: str) -> str:
    """Render the template's `module.json` with the name and the engine version set."""
    template = read_json_object(engine_root.joinpath(*TEMPLATE_PARTS, MODULE_FILE_NAME))
    module = {"name": name, "engine_version": engine_version}
    module.update({key: value for key, value in template.items() if key not in module})
    return render_json_object(module)


def _write_module(engine_root: Path, folder: Path, module_text: str) -> None:
    """Copy the template's files into the folder, create its empty folders, and write `module.json`."""
    shutil.copytree(engine_root.joinpath(*TEMPLATE_PARTS), folder, dirs_exist_ok=True)
    for name in FOLDERS_TO_CREATE:
        (folder / name).mkdir(parents=True, exist_ok=True)
    write_whole(folder / MODULE_FILE_NAME, module_text)


# CORE - MODULE CREATION ---------------------------------------------------------------- #


def create_module(
    folder: str,
    name: str,
    profile_folder: Optional[str] = None,
    engine_root: str = ENGINE_ROOT,
) -> CreatedModule:
    """Create a module in a folder with the label given, and add an entry for it to the load order of a profile when one is named. Problems come back as texts with nothing written."""
    result = CreatedModule()
    engine_root = Path(engine_root)
    target = Path(os.path.abspath(folder))
    target_problem = folder_problem(target)
    if target_problem:
        result.problems.append(target_problem)
    try:
        engine_version = str(read_engine_version(str(engine_root)))
    except ValueError as error:
        result.problems.append(str(error))
    load_order_file = None
    load_order = None
    if profile_folder is not None:
        profile = Path(os.path.abspath(profile_folder))
        load_order_file = profile / LOAD_ORDER_FILE_NAME
        if not profile.is_dir():
            result.problems.append(f"{profile} is not a folder")
        else:
            load_order, load_order_problem = _read_load_order(load_order_file, target, engine_root)
            if load_order_problem:
                result.problems.append(load_order_problem)
    if result.problems:
        return result

    existed = target.exists()
    try:
        _write_module(engine_root, target, _render_module_file(engine_root, name, engine_version))
        if load_order_file is not None and load_order is not None:
            entry = {"path": path_text(str(target), str(load_order_file.parent), str(engine_root))}
            load_order.setdefault("modules", []).append(entry)
            write_whole(load_order_file, render_json_object(load_order))
            result.entry = entry
    except (OSError, ValueError) as error:
        remove_written(target, existed)
        result.problems.append(f"cannot create the module: {error}")
    return result
