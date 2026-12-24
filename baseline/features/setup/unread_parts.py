"""The parts of a profile that can name secrets and cannot be read: a module, the profile that it extends, or an env file, each with the reason."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Mapping, Optional, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import DeclaredEnv, ModuleDeclaration, read_declaration
from baseline.features.modules.engine_version import read_engine_version
from baseline.features.profiles.env_file import env_file_path, read_env_file
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller, env_names_in
from baseline.features.profiles.envs import ResolvedEnvs
from baseline.features.profiles.profile_file import ProfileFile, resolve_path
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.features.setup.setup_run import SetupRun
from baseline.file_names import MODULE_FILE_NAME
from lib.documents.value_text import value_text
from lib.files.files import read_json_object_or_problem

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class UnreadPart:
    """A part that was not read: what it is with the reason, and whether this machine lacks it, as an empty env states."""

    text: str
    is_lacked: bool = False


# HELPERS ---------------------------------------------------------------- #


def _messages(issues: Issues) -> str:
    """Give the messages of some issues in one text."""
    return "; ".join(issue.message for issue in issues)


def _left_out_part(label: str, stated: Any, envs: ResolvedEnvs) -> UnreadPart:
    """Describe a part whose path is left out, by the env that leaves it out."""
    names = env_names_in(stated)
    secrets = [name for name in names if name in envs.secrets]
    if secrets:
        return UnreadPart(f"{label}, whose path uses {', '.join(secrets)}, a secret, which is never filled into a profile")
    empty = [name for name in names if envs.value_of(name) == ""]
    if empty:
        return UnreadPart(f"{label}, whose path uses {', '.join(empty)}, which is empty", is_lacked=True)
    return UnreadPart(f"{label}, whose path uses {', '.join(name for name in names if envs.value_of(name) is None)}, which is not set")


def _states_unusable_env(folder: Path, declaration: ModuleDeclaration) -> bool:
    """Tell whether a `module.json` states an env that its declaration leaves out for its form."""
    data, _problem = read_json_object_or_problem(folder / MODULE_FILE_NAME)
    stated = (data or {}).get("envs", {})
    return not isinstance(stated, dict) or len(stated) != len(declaration.envs)


# CORE - UNREAD PARTS ---------------------------------------------------------------- #


def read_module_envs(run: SetupRun, resolved: ResolvedProfile, profile: ProfileFile, name: str) -> Tuple[Mapping[str, DeclaredEnv], Optional[UnreadPart]]:
    """Give the envs that a module of a profile declares, loaded or not, and the module as an unread part when not all of them could be read."""
    label = f"the module {name} of the profile {profile.name}"
    path = EnvFiller(resolved.envs, profile.file, Issues()).fill(profile.modules[name], name)
    if path is LEFT_OUT:
        return {}, _left_out_part(label, profile.modules[name], resolved.envs)
    if not isinstance(path, str) or not path.strip():
        return {}, UnreadPart(f"{label}, whose path is not the path of a folder")
    folder = Path(resolve_path(path.strip(), profile.folder, str(run.machine.home), str(run.engine_root)))
    issues = Issues()
    declaration = read_declaration(folder, read_engine_version(str(run.engine_root)), issues)
    if declaration is None:
        return {}, UnreadPart(f"{label}: {_messages(issues)}")
    if _states_unusable_env(folder, declaration):
        return declaration.envs, UnreadPart(f"{label}, whose {MODULE_FILE_NAME} states envs in a form that cannot be used")
    return declaration.envs, None


def unread_base(run: SetupRun, resolved: ResolvedProfile) -> Optional[UnreadPart]:
    """Give the profile that the chain should go on with and does not, or None when the chain, whose first is the engine's own profile, is whole."""
    last = resolved.chain[1] if len(resolved.chain) > 1 else None
    if last is None or last.extends is None:
        return None
    label = f"the profile that {last.name} extends"
    stated = EnvFiller(resolved.envs, last.file, Issues()).fill(last.extends, label)
    if stated is LEFT_OUT:
        return _left_out_part(label, last.extends, resolved.envs)
    folder = resolve_path(value_text(stated), last.folder, str(run.machine.home), str(run.engine_root))
    if folder in [profile.folder for profile in resolved.chain]:
        return None
    return UnreadPart(f"{label}, which has no usable profile file in {folder}")


def unread_env_files(resolved: ResolvedProfile) -> List[UnreadPart]:
    """List each env file of a chain that is there and cannot be read."""
    unread: List[UnreadPart] = []
    for profile in resolved.chain:
        file, issues = env_file_path(profile.folder), Issues()
        if os.path.isfile(file) and read_env_file(profile.folder, issues) is None:
            unread.append(UnreadPart(f"{file}: {_messages(issues)}"))
    return unread
