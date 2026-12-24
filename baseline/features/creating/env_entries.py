"""Write a profile's `.local/env.json`: add each env that its values and its loaded modules name and that no file states, a value that is there staying as it is, and list those that are not set on this machine. Or set the values that are given, or move the secrets that stand among the envs."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Collection, Dict, List, Mapping, Optional

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import DeclaredEnv
from baseline.features.profiles.env_file import EnvValue, env_file_path
from baseline.features.profiles.layers import launched_and_project
from baseline.features.profiles.load_order import FIELD_PATH
from baseline.features.profiles.named_envs import named_envs, unset_envs
from baseline.features.profiles.profile_file import read_profile_file
from baseline.features.profiles.resolve import ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.file_names import ENVS_KEY, SECRETS_KEY, stock_profile_folder_of
from lib.files.files import read_json_object, read_json_object_or_problem, render_json_object, write_whole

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


# CORE - ENV ENTRIES ---------------------------------------------------------------- #


def write_env_values(file: Path, envs: Mapping[str, Optional[EnvValue]], secrets: Mapping[str, Optional[EnvValue]]) -> str:
    """Set envs in an env file, None for no value, every other one kept as it is, and give the problem that prevents it, or an empty text. A secret leaves `envs`."""
    try:
        data = read_json_object(file) if file.exists() else {}
        for key, values in ((ENVS_KEY, envs), (SECRETS_KEY, secrets)):
            part = data.get(key) or {}
            if not isinstance(part, dict):
                return f"{key} is not an object"
            if values:
                data[key] = {**part, **values}
        for name in set(secrets).intersection(data.get(ENVS_KEY) or {}):
            del data[ENVS_KEY][name]
        write_whole(file, render_json_object(data), follow_link=True, keep_mode=True)
    except (OSError, ValueError) as error:
        return str(error)
    return ""


def stated_envs(file: Path) -> Dict[str, Any]:
    """Give what an env file states under `envs`, or an empty object for a file that cannot be read."""
    data, _problem = read_json_object_or_problem(file)
    part = (data or {}).get(ENVS_KEY)
    return part if isinstance(part, dict) else {}


def move_secrets(file: Path, secrets: Collection[str], values: Mapping[str, Any]) -> Optional[str]:
    """Move each secret that an env file states under `envs` to `secrets`, where a value that is there stays, and else the one given holds. Give the problem that prevents it, or an empty text, or None when there is none to move."""
    found = [name for name in stated_envs(file) if name in secrets]
    if not found:
        return None
    data, _problem = read_json_object_or_problem(file)
    held = (data or {}).get(SECRETS_KEY)
    held = held if isinstance(held, dict) else {}
    return write_env_values(file, {}, {name: values.get(name) if held.get(name) is None else held[name] for name in found})


def add_env_entries(profile_folder: str, *, home_folder: str, engine_root: str, environ: Mapping[str, str], known_secrets: Collection[str] = ()) -> EnvEntries:
    """Add to the env file of a profile each env that it names and no file states, a declared or a known secret under `secrets`, and give what is not set. A profile that cannot be read gets nothing."""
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
        secrets = [name for name in missing if named[name].secret or name in known_secrets]
        entries.problem = write_env_values(Path(entries.file), dict.fromkeys(name for name in missing if name not in secrets), dict.fromkeys(secrets))
        entries.added = [] if entries.problem else missing
    entries.not_set = unset_envs(resolved, named, stated)
    return entries
