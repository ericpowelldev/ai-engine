"""Turn the short names that a profile gives to module folders into those folders, over the names it inherits. A name is a label for the profile's own text: everything after this goes by the folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Optional

from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.profile_file import ProfileFile, resolve_path
from baseline.file_names import PROFILE_MODULES_KEY
from lib.names.names import is_valid_path_name, real_path

# TYPES ---------------------------------------------------------------- #

# The folder of each name, or None for a name whose path has no value on this machine.
ModuleNames = Dict[str, Optional[str]]

# HELPERS ---------------------------------------------------------------- #


def _folder_of(name: str, stated: Any, profile: ProfileFile, filler: EnvFiller, home_folder: str, engine_root: str) -> Optional[str]:
    """Resolve the path of a name from the profile's folder, or give None when its env has no value or it is no path (the last is reported)."""
    place = f"{PROFILE_MODULES_KEY}.{name}"
    path = filler.fill(stated, place)
    if path is LEFT_OUT:
        return None
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        filler.issues.add(profile.file, f"{place} is not the path of a folder, so it is skipped")
        return None
    return resolve_path(path.strip(), profile.folder, home_folder, engine_root)


def name_of_folder(names: ModuleNames, folder: str) -> Optional[str]:
    """Give the first name that reaches a folder, or None when none does."""
    real = real_path(folder)
    return next((name for name, named in names.items() if named is not None and real_path(named) == real), None)


# CORE - MODULE NAMES ---------------------------------------------------------------- #


def lay_over_names(names: ModuleNames, profile: ProfileFile, filler: EnvFiller, home_folder: str, engine_root: str) -> List[str]:
    """Lay the names that a profile gives over the inherited ones in place, and list those whose path has a value. A name whose path has none keeps the inherited folder."""
    own: ModuleNames = {}
    for name, stated in profile.modules.items():
        if not is_valid_path_name(name):
            filler.issues.add(profile.file, f"{PROFILE_MODULES_KEY}: the name {name!r} is not lowercase letters and digits joined by single hyphens, so it is skipped")
            continue
        folder = _folder_of(name, stated, profile, filler, home_folder, engine_root)
        if folder is None:
            names.setdefault(name, None)
            continue
        other = name_of_folder(own, folder)
        if other is not None:
            filler.issues.add(profile.file, f"{PROFILE_MODULES_KEY}: {other} and {name} are both names of {folder}")
        inherited = names.get(name)
        if inherited is not None and real_path(inherited) != real_path(folder):
            filler.issues.add(profile.file, f"{PROFILE_MODULES_KEY}: the inherited name {name} is given another folder, {folder}, in place of {inherited}, which what lies beneath keeps")
        own[name] = folder
        names[name] = folder
    return list(own)
