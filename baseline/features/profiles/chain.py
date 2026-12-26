"""Follow the `extends` of a profile to the engine's own profile and give the chain, base first, with the env file of each profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Mapping, Optional

from baseline.features.issues.issues import Issues
from baseline.features.profiles.env_file import EnvFile, read_env_file
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.envs import resolve_envs
from baseline.features.profiles.profile_file import ProfileFile, read_profile_file, resolve_path
from baseline.file_names import PROFILE_EXTENDS_KEY
from lib.documents.value_text import value_text
from lib.names.system_paths import same_path

# TYPES ---------------------------------------------------------------- #


@dataclass
class ProfileChain:
    """The profiles of a chain, and the env files that they have, both with the engine's own profile first and the launched one last."""

    profiles: List[ProfileFile] = field(default_factory=list)
    env_files: List[EnvFile] = field(default_factory=list)


# HELPERS ---------------------------------------------------------------- #


def _engine_profile(stock_folder: str, issues: Issues) -> ProfileFile:
    """Read the engine's own profile. When its file is unusable, a profile named for its folder stands in."""
    profile = read_profile_file(stock_folder, issues)
    if profile is not None:
        return profile
    return ProfileFile(folder=stock_folder, name=os.path.basename(stock_folder))


def _add_beneath(chain: ProfileChain, profile: ProfileFile, issues: Issues) -> None:
    """Add a profile beneath those of a chain, with its env file when it has one."""
    env_file = read_env_file(profile.folder, issues)
    if env_file is not None:
        chain.env_files.insert(0, env_file)
    chain.profiles.insert(0, profile)


def _extended_folder(chain: ProfileChain, home_folder: str, engine_root: str, issues: Issues, environ: Mapping[str, str]) -> Optional[str]:
    """Give the folder that the last read profile of a chain extends, filled from the envs of the profiles read so far, or None when it extends none."""
    profile = chain.profiles[0]
    if profile.extends is None:
        return None
    stated = EnvFiller(resolve_envs(chain.env_files, environ), profile.file, issues).fill(profile.extends, PROFILE_EXTENDS_KEY)
    return None if stated is LEFT_OUT else resolve_path(value_text(stated), profile.folder, home_folder, engine_root)


# CORE - PROFILE CHAIN ---------------------------------------------------------------- #


def read_chain(launched_folder: str, stock_folder: str, home_folder: str, engine_root: str, issues: Issues, environ: Mapping[str, str]) -> ProfileChain:
    """Give the chain of a profile, engine's own profile first and the launched profile last. A profile that is missing or comes back to one already in the chain sends the rest of the chain to the engine's own profile, with a warning."""
    stock_folder = os.path.abspath(stock_folder)
    chain = ProfileChain()
    seen: List[str] = []
    folder: Optional[str] = os.path.abspath(launched_folder)
    while folder is not None and not same_path(folder, stock_folder):
        seen.append(folder)
        profile = read_profile_file(folder, issues)
        if profile is None:
            issues.add(folder, "this profile cannot be read, so the chain goes on to the engine's own profile from here")
            break
        _add_beneath(chain, profile, issues)
        folder = _extended_folder(chain, home_folder, engine_root, issues, environ)
        if folder is not None and any(same_path(folder, one) for one in seen):
            issues.add(profile.folder, f"extends {folder}, which is already in the chain, so the chain ends here")
            break
    _add_beneath(chain, _engine_profile(stock_folder, issues), issues)
    return chain
