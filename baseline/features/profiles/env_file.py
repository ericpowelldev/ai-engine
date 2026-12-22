"""Read the envs of one machine from a profile's `.local/env.json`: each value under `envs` or `secrets`, and the names that count as secrets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, Optional, Union

from baseline.features.issues.issues import Issues
from baseline.file_names import ENV_FILE_NAME, ENVS_KEY, LOCAL_FOLDER_NAME, SECRETS_KEY
from lib.files.files import read_json_object_or_problem

# TYPES ---------------------------------------------------------------- #

# The value of an env that is set.
EnvValue = Union[str, int, float, bool]


@dataclass(frozen=True)
class EnvFile:
    """One `env.json` as read: each env that it sets, secrets included, every name it states, those it states as `null` too, and the names it states as secrets."""

    file: str
    values: Dict[str, EnvValue] = field(default_factory=dict)
    stated: FrozenSet[str] = frozenset()
    secrets: FrozenSet[str] = frozenset()


# HELPERS ---------------------------------------------------------------- #


def env_file_path(profile_folder: str) -> str:
    """Give the path of the env file of a profile's folder."""
    return os.path.join(profile_folder, LOCAL_FOLDER_NAME, ENV_FILE_NAME)


def _part(data: dict, key: str, file: str, issues: Issues) -> Dict[str, Optional[EnvValue]]:
    """Read `envs` or `secrets`: each name with its value, where a value of another form is reported and counts as not set."""
    part = data.get(key)
    if part is None:
        return {}
    if not isinstance(part, dict):
        issues.add(file, f"{key} is not an object, so it is ignored")
        return {}
    kept: Dict[str, Optional[EnvValue]] = {}
    for name, value in part.items():
        usable = value is None or isinstance(value, (str, int, float))
        if not usable:
            issues.add(file, f"{key}: the value of {name} is not a text, a number, true, false, or null, so it is ignored")
        kept[name] = value if usable else None
    return kept


# CORE - ENV FILE READING ---------------------------------------------------------------- #


def read_env_file(profile_folder: str, issues: Issues) -> Optional[EnvFile]:
    """Read the env file of a profile's folder, or give None when it is missing, or unusable (the last is reported)."""
    file = env_file_path(profile_folder)
    if not os.path.isfile(file):
        return None
    data, problem = read_json_object_or_problem(Path(file))
    if data is None:
        issues.add(file, problem)
        return None
    for key in data:
        if key not in (ENVS_KEY, SECRETS_KEY):
            issues.add(file, f"{key} is not a field of the file, so it is ignored")
    envs, secrets = _part(data, ENVS_KEY, file, issues), _part(data, SECRETS_KEY, file, issues)
    merged = {**envs, **secrets}
    return EnvFile(
        file=file,
        values={name: value for name, value in merged.items() if value is not None},
        stated=frozenset(merged),
        secrets=frozenset(secrets),
    )
