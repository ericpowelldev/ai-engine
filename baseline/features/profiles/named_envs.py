"""List the envs that a resolved profile names, by the values of its profiles and by the declarations of its modules, and those that are not set on this machine."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence

from baseline.features.modules.declaration import DeclaredEnv
from baseline.features.profiles.env_filling import env_names_in
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.profiles.profile_file import ProfileFile
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.file_names import PROFILE_DESCRIPTION_KEY, PROFILE_NAME_KEY

# CORE - NAMED ENVS ---------------------------------------------------------------- #


def env_names_of(profile: ProfileFile, *, with_extends: bool = True) -> List[str]:
    """List the envs that the values of a profile name, its name and description as stated too. `with_extends` is false for a project's profile, whose `extends` is never followed."""
    texts = profile.stated_texts or {PROFILE_NAME_KEY: profile.name, PROFILE_DESCRIPTION_KEY: profile.description}
    extends = profile.extends if with_extends else None
    return env_names_in([*texts.values(), extends, profile.modules, profile.load_order, profile.configuration, profile.limits])


def named_envs(
    resolved: ResolvedProfile, profiles: Optional[Sequence[ProfileFile]] = None, modules: Optional[Sequence[LoadedModule]] = None
) -> Dict[str, DeclaredEnv]:
    """Map each env that the profiles and the modules given name, all of the resolved profile's when none are given, to its declaration, an empty one for an env that only a value uses."""
    named: Dict[str, DeclaredEnv] = {}
    for module in resolved.modules if modules is None else modules:
        for name, env in module.declaration.envs.items():
            known = named.get(name, DeclaredEnv())
            named[name] = DeclaredEnv(known.description or env.description, known.secret or env.secret, known.filled_with or env.filled_with)
    for profile in resolved.profiles if profiles is None else profiles:
        for name in env_names_of(profile, with_extends=profile is not resolved.project_profile):
            named.setdefault(name, DeclaredEnv())
    return named


def unset_envs(resolved: ResolvedProfile, named: Dict[str, DeclaredEnv], also: Iterable[str] = ()) -> Dict[str, str]:
    """Map each env of those named, and of `also`, that is not set on this machine to its description, empty when no module gives one, in the order of the names."""
    return {name: named.get(name, DeclaredEnv()).description for name in sorted(set(named).union(also)) if resolved.envs.value_of(name) is None}
