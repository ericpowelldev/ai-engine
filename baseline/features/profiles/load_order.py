"""Lay the load order of a profile over the one it inherits: a list of names, where one mark stands for every inherited module that the list does not name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.module_names import ModuleNames, name_of_folder
from baseline.features.profiles.profile_file import ProfileFile
from baseline.file_names import INHERITED_MODULES_MARK, MODULE_FILE_NAME, PROFILE_LOAD_ORDER_KEY
from lib.names.names import real_path

# TYPES ---------------------------------------------------------------- #


@dataclass
class LoadOrderEntry:
    """One module that a profile names: its folder, whether it is on, the settings that each file lays over it in order, the file that each field comes from, and whether it is the baseline, which is always first and on."""

    path: str
    enabled: bool = True
    option_layers: List[Tuple[str, dict]] = field(default_factory=list)
    sources: Dict[str, str] = field(default_factory=dict)
    is_baseline: bool = False


@dataclass
class LoadOrder:
    """The load order as the profiles read so far leave it: every named module by the real path of its folder, the names, the real paths in order without the baseline, and for each real path that no longer loads by its place, the file that says so."""

    entries: Dict[str, LoadOrderEntry] = field(default_factory=dict)
    names: ModuleNames = field(default_factory=dict)
    order: List[str] = field(default_factory=list)
    left_out: Dict[str, str] = field(default_factory=dict)
    without_module: Dict[str, str] = field(default_factory=dict)


# CONSTANTS ---------------------------------------------------------------- #

FIELD_PATH = "path"
FIELD_ENABLED = "enabled"

# The key under which an entry's sources name the file that set its position.
FIELD_PLACE = "place"

# HELPERS ---------------------------------------------------------------- #


def has_module(path: str) -> bool:
    """Tell whether a folder holds a `module.json`."""
    return os.path.isfile(os.path.join(path, MODULE_FILE_NAME))


def _stated_names(profile: ProfileFile, filler: EnvFiller) -> List[str]:
    """List the names of a profile's load order as filled, without each one that has no value or is no text (the last is reported)."""
    names: List[str] = []
    for item in profile.load_order:
        name = filler.fill(item, PROFILE_LOAD_ORDER_KEY)
        if name is LEFT_OUT:
            continue
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
        else:
            filler.issues.add(profile.file, f"{PROFILE_LOAD_ORDER_KEY}: {name!r} is not the name of a module, so it is skipped")
    return names


def _listed_folder(state: LoadOrder, name: str, listed: List[str], profile: ProfileFile, filler: EnvFiller) -> Optional[str]:
    """Give the real path of a listed name, or None for one that is skipped, with an issue unless its path has no value on this machine."""
    if name not in state.names:
        problem = "is not the name of a module, so it is skipped"
    elif state.names[name] is None:
        return None
    else:
        real = real_path(state.names[name])
        entry = state.entries[real]
        if entry.is_baseline:
            problem = "is the baseline, which is always first, so it is ignored"
        elif real in listed:
            problem = "is listed twice, so the later one is skipped"
        elif not has_module(entry.path):
            state.without_module[real] = profile.file
            problem = f"names {entry.path}, which holds no {MODULE_FILE_NAME}, so it is skipped"
        else:
            return real
    filler.issues.add(profile.file, f"{PROFILE_LOAD_ORDER_KEY}: {name} {problem}")
    return None


def _listed_order(state: LoadOrder, names: List[str], profile: ProfileFile, filler: EnvFiller) -> Tuple[List[str], Optional[int]]:
    """Give the real paths of the names that a load order lists, in order, and the position among them of the mark for the inherited modules, or None when it has none."""
    listed: List[str] = []
    mark: Optional[int] = None
    for name in names:
        if name != INHERITED_MODULES_MARK:
            real = _listed_folder(state, name, listed, profile, filler)
            if real is not None:
                listed.append(real)
        elif mark is None:
            mark = len(listed)
        else:
            filler.issues.add(profile.file, f"{PROFILE_LOAD_ORDER_KEY}: {INHERITED_MODULES_MARK} is listed twice, so the later one is ignored")
    return listed, mark


def _leave_out(state: LoadOrder, lost: List[str], profile: ProfileFile, filler: EnvFiller) -> None:
    """Note the inherited modules that a whole order lacks, and name those that are on in one issue."""
    state.left_out.update(dict.fromkeys(lost, profile.file))
    on = [state.entries[real].path for real in lost if state.entries[real].enabled]
    if on:
        named = ", ".join(name_of_folder(state.names, path) or path for path in on)
        filler.issues.add(profile.file, f"{PROFILE_LOAD_ORDER_KEY} has no {INHERITED_MODULES_MARK} and lacks inherited modules, which do not load: {named}")


# CORE - LOAD ORDER ---------------------------------------------------------------- #


def add_named_folders(state: LoadOrder, names: List[str], file: str) -> None:
    """Give each folder that a profile names an entry, when it has none yet."""
    for name in names:
        path = state.names[name]
        state.entries.setdefault(real_path(path), LoadOrderEntry(path=path, sources={FIELD_PATH: file, FIELD_ENABLED: file}))


def lay_over_order(state: LoadOrder, profile: ProfileFile, filler: EnvFiller) -> None:
    """Lay the list of a profile over the inherited order in place. With no list, or an empty one, the inherited order stays, and a list without the mark is the whole order."""
    names = _stated_names(profile, filler)
    if not names:
        return
    listed, mark = _listed_order(state, names, profile, filler)
    rest = [real for real in state.order if real not in listed]
    if mark is None:
        _leave_out(state, rest, profile, filler)
        state.order = listed
    else:
        state.order = [*listed[:mark], *rest, *listed[mark:]]
    for real in listed:
        state.entries[real].sources[FIELD_PLACE] = profile.file
        state.left_out.pop(real, None)


def report_unlisted_names(state: LoadOrder, named_by: Dict[str, str], issues: Issues) -> None:
    """Report each folder that a profile names and no load order lists, which therefore does not load, given the file that names each real path first."""
    for real, file in named_by.items():
        reached = real in state.order or real in state.left_out or real in state.without_module
        if reached or state.entries[real].is_baseline:
            continue
        path = state.entries[real].path
        state.left_out[real] = file
        issues.add(file, f"{name_of_folder(state.names, path) or path} is named and is in no load order, so it does not load")
