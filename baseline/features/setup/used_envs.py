"""The envs that the profiles of a process folder use, as the profiles resolve now: which profile names which env, which names are secrets, and what was not read and can name more of them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import DeclaredEnv
from baseline.features.profiles.env_file import EnvValue, read_env_file
from baseline.features.profiles.env_filling import env_names_in
from baseline.features.profiles.envs import resolve_envs
from baseline.features.profiles.named_envs import named_envs
from baseline.features.profiles.resolve import ProfileFolderError, ResolvedProfile, resolve_profile_folder
from baseline.features.setup.setup_run import SetupRun
from baseline.features.setup.unread_parts import UnreadPart, read_module_envs, unread_base, unread_env_files
from baseline.file_names import stock_profile_folder_of

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class UsedProfile:
    """One profile: its chain by name and by folder, itself first and the engine's own profile only among the folders, each env that it names, and those of them that decide its chain and the folders of its modules."""

    names: Tuple[str, ...]
    folders: Tuple[str, ...]
    envs: Mapping[str, DeclaredEnv]
    deciding_envs: Tuple[str, ...]

    @property
    def name(self) -> str:
        """Give the profile's own name."""
        return self.names[0]

    @property
    def folder(self) -> str:
        """Give the profile's own folder."""
        return self.folders[0]

    def own_value(self, env: str) -> Optional[EnvValue]:
        """Read the value of an env in the profile's own env file, or give None."""
        env_file = read_env_file(self.folder, Issues())
        return env_file.values.get(env) if env_file is not None else None

    def value_of(self, env: str, environ: Mapping[str, str]) -> Optional[EnvValue]:
        """Read the value of an env in the env files of the chain, else in an environment, or give None."""
        read = [read_env_file(folder, Issues()) for folder in reversed(self.folders)]
        return resolve_envs([env_file for env_file in read if env_file is not None], environ, [env]).value_of(env)


@dataclass
class UsedEnvs:
    """What the profiles use now: each profile that can be read, a base before the profiles that extend it, the names that are secrets, those that a loaded module declares, the parts that were not read, and the folders of the profiles left out since an earlier one has their name."""

    profiles: List[UsedProfile] = field(default_factory=list)
    secrets: Set[str] = field(default_factory=set)
    declared: Set[str] = field(default_factory=set)
    unread: List[UnreadPart] = field(default_factory=list)
    same_names: List[str] = field(default_factory=list)


# HELPERS ---------------------------------------------------------------- #


def _used_profile(resolved: ResolvedProfile, stock_folder: str) -> UsedProfile:
    """Describe a resolved profile by its chain and its envs."""
    chain = resolved.chain[::-1]
    return UsedProfile(
        names=tuple(profile.name for profile in chain if profile.folder != stock_folder),
        folders=tuple(profile.folder for profile in chain),
        envs=named_envs(resolved),
        deciding_envs=tuple(env_names_in([part for profile in chain for part in (profile.extends, profile.modules)])),
    )


def _add_names(used: UsedEnvs, run: SetupRun, resolved: ResolvedProfile) -> None:
    """Add the secrets of a profile, those that its env files hold and those that any module it names declares, loaded or not, with the names that its loaded modules declare and what was not read."""
    used.secrets |= resolved.envs.secrets
    used.declared.update(name for module in resolved.modules for name in module.declaration.envs)
    unread = [unread_base(run, resolved), *unread_env_files(resolved)]
    for profile in resolved.chain:
        for name in profile.modules:
            envs, unread_module = read_module_envs(run, resolved, profile, name)
            used.secrets.update(env_name for env_name, env in envs.items() if env.secret)
            unread.append(unread_module)
    used.unread += [part for part in dict.fromkeys(unread) if part is not None and part not in used.unread]


def _add_left_out_secrets(used: UsedEnvs, run: SetupRun, folders: Iterable[str]) -> None:
    """Add the secrets of the profiles that the machine does not use. What was not read of them counts as what this machine lacks, so nothing is to be done about it."""
    for folder in folders:
        aside = read_used_envs(run, [folder])
        used.secrets |= aside.secrets
        unread = aside.unread if aside.profiles or aside.unread else [UnreadPart(f"the profile in {folder}, which cannot be read")]
        lacked = [replace(part, is_lacked=True) for part in unread]
        used.unread += [part for part in lacked if part not in used.unread]


# CORE - USED ENVS ---------------------------------------------------------------- #


def without_extending(profiles: Sequence[UsedProfile]) -> List[UsedProfile]:
    """Leave out each profile that extends another one of the list, since it gets that one's values."""
    folders = {profile.folder for profile in profiles}
    return [profile for profile in profiles if not folders.intersection(profile.folders[1:])]


def read_used_envs(run: SetupRun, folders: Iterable[str], left_out: Iterable[str] = ()) -> UsedEnvs:
    """Read what the profiles of some folders use. One that cannot be read is left out, since making it ready says why. The profiles that the machine does not use add only their secrets and what was not read of them."""
    used = UsedEnvs()
    stock_folder = stock_profile_folder_of(str(run.engine_root))
    found: Dict[str, UsedProfile] = {}
    for folder in folders:
        try:
            resolved = resolve_profile_folder(folder, None, str(run.engine_root), str(run.machine.home), Issues(), environ=run.environ)
        except ProfileFolderError:
            continue
        profile = _used_profile(resolved, stock_folder)
        _add_names(used, run, resolved)
        if not profile.names:
            env_file = read_env_file(folder, Issues())
            used.secrets |= env_file.secrets if env_file is not None else set()
            used.unread.append(UnreadPart(f"the profile in {folder}, whose profile file cannot be used"))
        elif found.setdefault(profile.name, profile) is not profile:
            used.same_names.append(profile.folder)
    used.profiles = sorted(found.values(), key=lambda profile: len(profile.folders))
    _add_left_out_secrets(used, run, left_out)
    return used
