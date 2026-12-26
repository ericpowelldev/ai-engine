"""Resolve the envs of a profile: the values of its env files merged, the real environment for each that has none, and the names that are secrets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, Mapping, Optional, Sequence

from baseline.features.launching.variables import environment_name, recorded_file_envs
from baseline.features.profiles.env_file import EnvFile, EnvValue
from baseline.features.profiles.merge import lay_over

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class ResolvedEnvs:
    """The envs of a session with the file each value comes from, an empty one included, the names that are secrets, and the real environment, which gives the value of a name that has none."""

    values: Dict[str, EnvValue] = field(default_factory=dict)
    sources: Dict[str, str] = field(default_factory=dict)
    secrets: FrozenSet[str] = frozenset()
    environ: Mapping[str, str] = field(default_factory=dict, repr=False)

    def value_of(self, name: str) -> Optional[EnvValue]:
        """Give the value of an env, which is an empty text when the env is empty, or None when it is not set."""
        return value_or_environment(self.values, self.environ, name)

    def is_from_environment(self, name: str) -> bool:
        """Tell whether the value of an env comes from the real environment, where it is a text whatever it stands for."""
        return name not in self.values or self.sources.get(name) == REAL_ENVIRONMENT_SOURCE


# CONSTANTS ---------------------------------------------------------------- #

# The source of an env's value that the real environment gives.
REAL_ENVIRONMENT_SOURCE = "the environment"

# HELPERS ---------------------------------------------------------------- #


def value_or_environment(values: Mapping[str, EnvValue], environ: Mapping[str, str], name: str) -> Optional[EnvValue]:
    """Give the value of an env that the values hold, an empty one included, else that of the real environment, or None when neither sets it."""
    return values[name] if name in values else environ.get(name) or environ.get(environment_name(name)) or None

def _real_environment(environ: Mapping[str, str]) -> Mapping[str, str]:
    """Give an environment without the variables that a script's start set from an env file, which are no values of the machine."""
    from_files = {environment_name(name) for name in recorded_file_envs(environ)}
    return {name: value for name, value in environ.items() if environment_name(name) not in from_files} if from_files else environ


# CORE - ENVS ---------------------------------------------------------------- #


def resolve_envs(files: Sequence[EnvFile], environ: Mapping[str, str], declared: Iterable[str] = (), declared_secrets: Iterable[str] = ()) -> ResolvedEnvs:
    """Merge the values of every file in order, and take from the real environment each env that is stated or declared and has no value, or an empty one."""
    environ = _real_environment(environ)
    values: Dict[str, EnvValue] = {}
    sources: Dict[str, str] = {}
    for env_file in files:
        lay_over(values, sources, env_file.values, env_file.file)
    stated = {name for env_file in files for name in env_file.stated}
    for name in stated.union(declared):
        if values.get(name, "") == "" and environ.get(name):
            values[name] = environ[name]
            sources[name] = REAL_ENVIRONMENT_SOURCE
    secrets = frozenset(declared_secrets).union(*(env_file.secrets for env_file in files))
    return ResolvedEnvs(values=values, sources=sources, secrets=secrets, environ=environ)
