"""Add a module to a `profile.json`: its short name, made from its folder, with its path in `modules`, and its place at the end of `load_order`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Optional, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.profiles.module_names import ModuleNames, name_of_folder
from baseline.features.profiles.profile_file import in_profile_order
from baseline.features.profiles.resolve import inherited_and_own_names
from baseline.file_names import INHERITED_MODULES_MARK, PROFILE_FILE_NAME, PROFILE_LOAD_ORDER_KEY, PROFILE_MODULES_KEY
from lib.files.files import read_json_object_or_problem
from lib.names.names import path_words

# HELPERS ---------------------------------------------------------------- #


def _name_problem(name: str, folder: Path, names: ModuleNames) -> Optional[str]:
    """Say why a module cannot get a short name in a profile: its folder's name has no letter or digit to make one of, the name is taken, or the folder has a name already."""
    if not name:
        return f"no short name can be made from the folder {folder}: its name has no letter or digit of ASCII"
    if name in names:
        return f"the short name {name} is taken in the profile, by {names[name] or 'a module whose path is not set'}: give the module's folder another name"
    reached = name_of_folder(names, str(folder))
    return f"the profile already names {folder}, as {reached}" if reached else None


def _form_problem(data: dict) -> Optional[str]:
    """Say why a profile file cannot take a module: a part that would hold it has another form."""
    for key, wanted, described in ((PROFILE_MODULES_KEY, dict, "an object"), (PROFILE_LOAD_ORDER_KEY, list, "a list")):
        if not isinstance(data.get(key) or wanted(), wanted):
            return f"{key} in {PROFILE_FILE_NAME} is not {described}"
    return None


# CORE - MODULES OF A PROFILE ---------------------------------------------------------------- #


def read_profile_for_module(profile_folder: Path, module_folder: Path, engine_root: Path, home_folder: str, environ: Mapping[str, str]) -> Tuple[dict, str, Optional[str]]:
    """Read the `profile.json` that gets a module and make the module's short name, giving both, with the problem that refuses it."""
    file = profile_folder / PROFILE_FILE_NAME
    if not file.is_file():
        return {}, "", f"{profile_folder} has no {PROFILE_FILE_NAME}, so it is no profile"
    data, problem = read_json_object_or_problem(file)
    if data is None:
        return {}, "", problem
    name = path_words(module_folder)
    names = inherited_and_own_names(str(profile_folder), home_folder, str(engine_root), Issues(), environ)
    return data, name, _form_problem(data) or _name_problem(name, module_folder, names)


def with_module(data: dict, name: str, path: str) -> dict:
    """Give the parts of a profile file with a module named and listed last, where a profile with no load order lists the inherited modules before it."""
    return in_profile_order(
        {
            **data,
            PROFILE_MODULES_KEY: {**(data.get(PROFILE_MODULES_KEY) or {}), name: path},
            PROFILE_LOAD_ORDER_KEY: [*(data.get(PROFILE_LOAD_ORDER_KEY) or [INHERITED_MODULES_MARK]), name],
        }
    )
