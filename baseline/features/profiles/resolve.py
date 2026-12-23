"""Resolve a profile: its chain with a project's profile laid over it, the envs, the load order, the loaded modules with their settings, and the limits, in that order."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import read_declaration
from baseline.features.modules.engine_version import Version, read_engine_version
from baseline.features.profiles.configuration import lay_over_configuration
from baseline.features.profiles.env_file import EnvFile, env_file_path
from baseline.features.profiles.env_filling import EnvFiller, env_names_in
from baseline.features.profiles.envs import ResolvedEnvs, resolve_envs
from baseline.features.profiles.layers import LaidProfiles, ProfileLayers, launched_and_project, read_layers
from baseline.features.profiles.limits import resolve_limits
from baseline.features.profiles.load_order import FIELD_ENABLED, LoadOrder, LoadOrderEntry, add_named_folders, lay_over_order, report_unlisted_names
from baseline.features.profiles.loaded_modules import REASON_NO_MODULE, REASON_NOT_LISTED, REASON_OFF, LoadedModule, SkippedEntry, load_modules
from baseline.features.profiles.module_names import ModuleNames, lay_over_names
from baseline.features.profiles.profile_file import ProfileFile, read_profile_file
from baseline.features.profiles.profile_texts import with_filled_texts
from baseline.features.profiles.settings import resolve_settings
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    PROFILE_CONFIGURATION_KEY,
    PROFILE_EXTENDS_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    stock_profile_folder_of,
)
from lib.names.names import real_path

# TYPES ---------------------------------------------------------------- #


class ProfileFolderError(Exception):
    """A folder that cannot be resolved as a profile, with the reason as its message."""


@dataclass
class ResolvedProfile(LaidProfiles):
    """One launched profile resolved: its chain (base first), a project's profile laid over it, the load order, the loaded modules in order, the entry of every module that the profiles name, the skipped entries, the envs, the env files that were read, the limits in effect by group with the file that set each, and the engine's own limits."""

    profile: ProfileFile
    chain: List[ProfileFile]
    project_profile: Optional[ProfileFile] = None
    entries: List[LoadOrderEntry] = field(default_factory=list)
    modules: List[LoadedModule] = field(default_factory=list)
    named: List[LoadOrderEntry] = field(default_factory=list)
    skipped: List[SkippedEntry] = field(default_factory=list)
    envs: ResolvedEnvs = field(default_factory=ResolvedEnvs)
    env_files: List[EnvFile] = field(default_factory=list)
    limits: Dict[str, Any] = field(default_factory=dict)
    limit_sources: Dict[str, str] = field(default_factory=dict)
    limit_defaults: Dict[str, Any] = field(default_factory=dict)


# HELPERS ---------------------------------------------------------------- #


def _skipped_by_order(state: LoadOrder) -> List[SkippedEntry]:
    """List the named modules that have no place in the load order, each with the file that decides it: one that is off, one with no `module.json`, and one that the order leaves out."""
    skipped = [SkippedEntry(state.entries[real].path, file, REASON_NO_MODULE) for real, file in state.without_module.items() if real not in state.order]
    for real, file in state.left_out.items():
        entry = state.entries[real]
        skipped.append(SkippedEntry(entry.path, file, REASON_NOT_LISTED) if entry.enabled else SkippedEntry(entry.path, entry.sources[FIELD_ENABLED], REASON_OFF))
    return skipped


# CORE - LOAD ORDER ---------------------------------------------------------------- #


def _lay_over_profiles(profiles: Sequence[ProfileFile], envs: ResolvedEnvs, home_folder: str, engine_root: str, issues: Issues) -> LoadOrder:
    """Lay the names, the configuration, and the load order of each profile over those before it, the first being the engine's own."""
    baseline = os.path.join(engine_root, BASELINE_FOLDER_NAME)
    state = LoadOrder(entries={real_path(baseline): LoadOrderEntry(path=baseline, is_baseline=True)})
    named_by: Dict[str, str] = {}
    for profile in profiles:
        filler = EnvFiller(envs, profile.file, issues)
        own_names = lay_over_names(state.names, profile, filler, home_folder, engine_root)
        add_named_folders(state, own_names, profile.file)
        for name in own_names:
            named_by.setdefault(real_path(state.names[name]), profile.file)
        lay_over_configuration(state, profile, filler)
        lay_over_order(state, profile, filler)
    report_unlisted_names(state, named_by, issues)
    return state


def resolve_load_order(
    profiles: Sequence[ProfileFile], envs: ResolvedEnvs, home_folder: str, engine_root: str, issues: Issues
) -> Tuple[List[LoadOrderEntry], List[SkippedEntry], List[LoadOrderEntry]]:
    """Give the load order of the profiles, each laid over those before it, which starts with the baseline, the entries skipped by their place, and the entry of every module that they name, the baseline's among them."""
    state = _lay_over_profiles(profiles, envs, home_folder, engine_root, issues)
    baseline = [entry for entry in state.entries.values() if entry.is_baseline]
    return [*baseline, *(state.entries[real] for real in state.order)], _skipped_by_order(state), list(state.entries.values())


# CORE - ENVS ---------------------------------------------------------------- #


def _early_values(profile: ProfileFile) -> Dict[str, Any]:
    """Give the values of a profile that are filled once every env file is read and before any `module.json` is, by their place in it."""
    enabled = {name: stated.get(FIELD_ENABLED) for name, stated in profile.configuration.items() if isinstance(stated, dict)}
    return {
        PROFILE_MODULES_KEY: profile.modules,
        PROFILE_LOAD_ORDER_KEY: profile.load_order,
        f"{FIELD_ENABLED} of {PROFILE_CONFIGURATION_KEY}": enabled,
    }


def _report_filled_secrets(profile: ProfileFile, place: str, value: Any, unknown: Set[str], envs: ResolvedEnvs, issues: Issues) -> None:
    """Report each env of a value that was filled in while it was not yet known to be a secret."""
    for name in env_names_in(value):
        if name in unknown and envs.value_of(name) not in (None, ""):
            issues.add(profile.file, f"{place}: the env {name} is a secret and was filled in before it was known to be one: take it out of the profile")


def _report_late_secrets(layers: ProfileLayers, file_envs: ResolvedEnvs, envs: ResolvedEnvs, issues: Issues) -> None:
    """Report each secret that decided the chain or which modules load. An `extends` knows the secrets of the env files read up to its profile, and the other values those of every file."""
    for index, profile in enumerate(layers.chain):
        read = {env_file_path(read_profile.folder) for read_profile in layers.chain[index:]}
        known = {name for env_file in layers.env_files if env_file.file in read for name in env_file.secrets}
        _report_filled_secrets(profile, PROFILE_EXTENDS_KEY, profile.extends, set(envs.secrets - known), envs, issues)
    for profile in layers.profiles:
        for place, value in _early_values(profile).items():
            _report_filled_secrets(profile, place, value, set(envs.secrets - file_envs.secrets), envs, issues)


def declared_envs(modules: Sequence[LoadedModule], env_files: Sequence[EnvFile], environ: Mapping[str, str]) -> ResolvedEnvs:
    """Resolve the envs of the files with those that the loaded modules declare, and the secrets among them."""
    declared = [(name, env.secret) for module in modules for name, env in module.declaration.envs.items()]
    return resolve_envs(env_files, environ, [name for name, _secret in declared], [name for name, secret in declared if secret])


# CORE - CONTENT TYPES ---------------------------------------------------------------- #


def _named_content_types(named: Sequence[LoadOrderEntry], modules: Sequence[LoadedModule], engine_version: Version) -> Set[str]:
    """Give the content-types of every module that the profiles name, loaded or not. Reading a module that does not load adds no issue, and one that cannot be read gives none."""
    loaded = {module.folder for module in modules}
    others = (read_declaration(Path(entry.path), engine_version, Issues()) for entry in named if entry.path not in loaded)
    declarations = [module.declaration for module in modules] + [declaration for declaration in others if declaration is not None]
    return {declared["name"] for declaration in declarations for declared in declaration.content_types}


# CORE - PROFILE TEXTS ---------------------------------------------------------------- #


def _with_texts(layers: ProfileLayers, envs: ResolvedEnvs, environ: Mapping[str, str], issues: Issues) -> Tuple[List[ProfileFile], Optional[ProfileFile]]:
    """Give the chain and the project's profile with their names and descriptions filled: the chain from its own env files, so that a project changes no name in it, and the project's profile with its file over them. Both refuse every secret of the session."""
    project = layers.project_profile
    project_file = env_file_path(project.folder) if project is not None else None
    chain_files = [env_file for env_file in layers.env_files if env_file.file != project_file]
    chain_envs = dataclasses.replace(resolve_envs(chain_files, environ), secrets=envs.secrets)
    chain = [with_filled_texts(profile, chain_envs, issues) for profile in layers.chain]
    return chain, with_filled_texts(project, envs, issues) if project is not None else None


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def _check_profile_folder(profile_folder: str) -> None:
    """Raise ProfileFolderError when a folder has no profile file."""
    if not os.path.isfile(os.path.join(profile_folder, PROFILE_FILE_NAME)):
        raise ProfileFolderError(f"{profile_folder} has no {PROFILE_FILE_NAME}, so it is no profile")


def resolve_profile(
    launched_folder: str,
    project_folder: Optional[str],
    stock_folder: str,
    home_folder: str,
    engine_root: str,
    engine_version: Version,
    issues: Issues,
    *,
    environ: Mapping[str, str],
) -> ResolvedProfile:
    """Resolve a launched profile, with a project's profile laid over it last when one is given."""
    layers = read_layers(launched_folder, project_folder, stock_folder, home_folder, engine_root, issues, environ)

    # Load Order //

    file_envs = resolve_envs(layers.env_files, environ)
    entries, order_skipped, named = resolve_load_order(layers.profiles, file_envs, home_folder, engine_root, issues)
    modules, load_skipped = load_modules(entries, engine_version, issues)

    # Envs, Settings, And Limits //

    envs = declared_envs(modules, layers.env_files, environ)
    _report_late_secrets(layers, file_envs, envs, issues)
    for module in modules:
        resolve_settings(module, envs, issues)
    content_types = _named_content_types(named, modules, engine_version)
    limits = resolve_limits(layers.profiles, content_types, envs, issues)
    chain, project_profile = _with_texts(layers, envs, environ, issues)

    return ResolvedProfile(
        profile=chain[-1],
        chain=chain,
        project_profile=project_profile,
        entries=entries,
        modules=modules,
        named=named,
        skipped=order_skipped + load_skipped,
        envs=envs,
        env_files=layers.env_files,
        limits=limits.values,
        limit_sources=limits.sources,
        limit_defaults=limits.defaults,
    )


def resolve_profile_folder(
    profile_folder: str,
    project_folder: Optional[str],
    engine_root: str,
    home_folder: str,
    issues: Issues,
    *,
    environ: Mapping[str, str],
) -> ResolvedProfile:
    """Resolve the profile of a folder under an engine's root, with a project's profile laid over it when given. Raises ProfileFolderError when the folder has no profile file or the engine's version file is unusable."""
    _check_profile_folder(profile_folder)
    try:
        engine_version = read_engine_version(engine_root)
    except ValueError as error:
        raise ProfileFolderError(str(error)) from error
    return resolve_profile(profile_folder, project_folder, stock_profile_folder_of(engine_root), home_folder, engine_root, engine_version, issues, environ=environ)


def read_named_profile(folder: str, issues: Issues, *, engine_root: str, home_folder: str, environ: Mapping[str, str]) -> Optional[ProfileFile]:
    """Give a launched profile with the name and description that resolving it gives, or None with an issue when it is unusable. Only the problems of its own file are reported: the others belong to the wiring."""
    if read_profile_file(folder, issues) is None:
        return None
    try:
        return resolve_profile_folder(folder, None, engine_root, home_folder, Issues(), environ=environ).profile
    except ProfileFolderError as error:
        issues.add(folder, str(error))
        return None


def resolve_profile_envs(profile_folder: str, project_folder: Optional[str], engine_root: str, home_folder: str, issues: Issues, *, environ: Mapping[str, str]) -> ResolvedEnvs:
    """Resolve only the envs that the files of a profile state, with a project's profile laid over it when given, reading no module. Raises ProfileFolderError when the folder has no profile file."""
    _check_profile_folder(profile_folder)
    layers = read_layers(profile_folder, project_folder, stock_profile_folder_of(engine_root), home_folder, engine_root, issues, environ)
    return resolve_envs(layers.env_files, environ)


def inherited_and_own_names(profile_folder: str, home_folder: str, engine_root: str, issues: Issues, environ: Mapping[str, str]) -> ModuleNames:
    """Give the folder of each short name that a profile's own text can use, its own and the inherited ones. A project's profile inherits those of the engine's own profile, since the profile it is laid over is not known here."""
    stock_folder = stock_profile_folder_of(engine_root)
    launched, project = launched_and_project(profile_folder, stock_folder)
    layers = read_layers(launched, project, stock_folder, home_folder, engine_root, issues, environ)
    return _lay_over_profiles(layers.profiles, resolve_envs(layers.env_files, environ), home_folder, engine_root, issues).names
