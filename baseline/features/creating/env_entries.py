"""Add to a profile's `.local/env.json` each env that its values and its loaded modules name and that no file states, and list those that are not set on this machine. A value that is there never changes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Mapping

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import DeclaredEnv
from baseline.features.profiles.env_file import env_file_path
from baseline.features.profiles.layers import launched_and_project
from baseline.features.profiles.load_order import FIELD_PATH
from baseline.features.profiles.named_envs import named_envs, unset_envs
from baseline.features.profiles.profile_file import read_profile_file
from baseline.features.profiles.resolve import ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.file_names import ENVS_KEY, SECRETS_KEY, stock_profile_folder_of
from lib.files.files import read_json_object, render_json_object, write_whole

# TYPES ---------------------------------------------------------------- #


@dataclass
class EnvEntries:
    """What a profile's env file got: the file, the names added to it, each env that is not set on this machine with its description, and the problem that kept the file as it was, or an empty text."""

    file: str
    added: List[str] = field(default_factory=list)
    not_set: Dict[str, str] = field(default_factory=dict)
    problem: str = ""


# HELPERS ---------------------------------------------------------------- #


def _resolve(folder: str, home_folder: str, engine_root: str, environ: Mapping[str, str]) -> ResolvedProfile:
    """Resolve a profile, a project's profile laid over the engine's own, since it is never launched alone."""
    launched, project = launched_and_project(folder, stock_profile_folder_of(engine_root))
    return resolve_profile_folder(launched, project, engine_root, home_folder, Issues(), environ=environ)


def _scoped_envs(resolved: ResolvedProfile) -> Dict[str, DeclaredEnv]:
    """Map each env that a profile is asked for to its declaration: those of its whole chain, or those of a project's profile alone, with the modules that it names."""
    project = resolved.project_profile
    if project is None:
        return named_envs(resolved)
    modules = [module for module in resolved.modules if module.entry.sources.get(FIELD_PATH) == project.file]
    return named_envs(resolved, [project], modules)


def _write_names(file: Path, envs: List[str], secrets: List[str]) -> str:
    """Add names with no value to an env file, everything there kept as it is, and give the problem that prevents it, or an empty text."""
    try:
        data = read_json_object(file) if file.exists() else {}
        for key, names in ((ENVS_KEY, envs), (SECRETS_KEY, secrets)):
            part = data.get(key) or {}
            if not isinstance(part, dict):
                return f"{key} is not an object"
            if names:
                data[key] = {**part, **dict.fromkeys(names)}
        write_whole(file, render_json_object(data), follow_link=True, keep_mode=True)
    except (OSError, ValueError) as error:
        return str(error)
    return ""


# CORE - ENV ENTRIES ---------------------------------------------------------------- #


def add_env_entries(profile_folder: str, *, home_folder: str, engine_root: str, environ: Mapping[str, str]) -> EnvEntries:
    """Add to the env file of a profile each env that it names and no file states, a declared secret under `secrets`, and give what is not set. A profile that cannot be read gets nothing."""
    folder = os.path.abspath(profile_folder)
    entries = EnvEntries(env_file_path(folder))
    if read_profile_file(folder, Issues()) is None:
        return entries
    try:
        resolved = _resolve(folder, home_folder, engine_root, environ)
    except ProfileFolderError as error:
        entries.problem = str(error)
        return entries
    named = _scoped_envs(resolved)
    stated = {name for env_file in resolved.env_files for name in env_file.stated}
    missing = sorted(set(named) - stated)
    if missing:
        secrets = [name for name in missing if named[name].secret]
        entries.problem = _write_names(Path(entries.file), [name for name in missing if name not in secrets], secrets)
        entries.added = [] if entries.problem else missing
    entries.not_set = unset_envs(resolved, named, stated)
    return entries
