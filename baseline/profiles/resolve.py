"""Resolve a profile: its chain, a project's profile laid over it, the load order, the loaded modules with their settings, and the envs."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Tuple

from baseline.file_names import LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_CONFIG_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME, stock_profile_folder_of
from baseline.issues.issues import Issues
from baseline.modules.declaration import ModuleDeclaration, read_declaration
from baseline.modules.engine_version import Version, read_engine_version
from baseline.profiles.chain import read_chain
from baseline.profiles.load_order import FIELD_ENABLED, LoadOrderEntry, LoadOrderFile, RawEntry, entry_with_path, lay_over_list, read_load_order_file
from baseline.profiles.merge import lay_over
from baseline.profiles.profile_file import ProfileFile, read_profile_file
from lib.files.files import NotAnObjectError, read_json_object

# TYPES ---------------------------------------------------------------- #


class ProfileFolderError(Exception):
    """A folder that cannot be resolved as a profile, with the reason as its message."""


@dataclass(frozen=True)
class SkippedEntry:
    """An entry of the load order that does not load: its name, its path if it has one, the file that decides it, and why."""

    name: str
    path: Optional[str]
    file: str
    reason: str


@dataclass
class LoadedModule:
    """A module that loads: its entry's name, its folder, its declaration, its entry, and its settings with the source of each value."""

    name: str
    folder: str
    declaration: ModuleDeclaration
    entry: LoadOrderEntry
    settings: dict = field(default_factory=dict)
    setting_sources: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ResolvedEnvs:
    """The envs of a session with the file each value comes from, and the names among them whose values are withheld."""

    values: Dict[str, str] = field(default_factory=dict)
    sources: Dict[str, str] = field(default_factory=dict)
    secrets: FrozenSet[str] = frozenset()


@dataclass
class ResolvedProfile:
    """One launched profile resolved: its chain (base first), a project's profile laid over it, the load order, the loaded modules in order, the skipped entries, and the envs."""

    profile: ProfileFile
    chain: List[ProfileFile]
    project_profile: Optional[ProfileFile] = None
    entries: List[LoadOrderEntry] = field(default_factory=list)
    modules: List[LoadedModule] = field(default_factory=list)
    skipped: List[SkippedEntry] = field(default_factory=list)
    envs: ResolvedEnvs = field(default_factory=ResolvedEnvs)


@dataclass(frozen=True)
class SettingsFile:
    """One `module-config.json` as read, with whether it is a `.local/` file and whether the engine's own profile states it."""

    file: str
    local: bool
    engine_owned: bool
    modules: Dict[str, dict] = field(default_factory=dict)
    envs: Dict[str, str] = field(default_factory=dict)
    secret_envs: List[str] = field(default_factory=list)
    every_env_secret: bool = False


# CONSTANTS ---------------------------------------------------------------- #

REASON_OFF = "off"
REASON_NO_PATH = "no path, and the inherited list lacks the name"
REASON_NO_MODULE = f"the path has no {MODULE_FILE_NAME}"
REASON_UNREADABLE = f"its {MODULE_FILE_NAME} cannot be used"
REASON_SAME_PATH = "another entry loads the module of its path"

# HELPERS ---------------------------------------------------------------- #


def _profile_files(folder: str, file_name: str) -> List[Tuple[str, bool]]:
    """Give a profile's shared file of a name, then its `.local/` file, each with whether it is local."""
    return [(os.path.join(folder, file_name), False), (os.path.join(folder, LOCAL_FOLDER_NAME, file_name), True)]


def _copy_entries(entries: List[LoadOrderEntry]) -> List[LoadOrderEntry]:
    """Copy a list of entries, so that laying over it leaves the original as it is."""
    return [copy.deepcopy(entry) for entry in entries]


def _read_object_file(file: str, label: str, issues: Issues) -> Optional[dict]:
    """Read a JSON object file: None when it is missing, or unusable (the last is reported)."""
    if not os.path.isfile(file):
        return None
    try:
        return read_json_object(Path(file))
    except NotAnObjectError:
        issues.add(file, f"the {label} does not hold an object, so it is ignored")
    except (OSError, ValueError) as error:
        issues.add(file, f"cannot read the {label}: {error}")
    return None


def _modules_part(data: dict, file: str, issues: Issues) -> Dict[str, dict]:
    """Read `modules`: each entry name with its settings object. Anything else is reported and left out."""
    value = data.get("modules", {})
    if not isinstance(value, dict):
        issues.add(file, "modules is not an object, so its settings are ignored")
        return {}
    kept: Dict[str, dict] = {}
    for name, settings in value.items():
        if not isinstance(settings, dict):
            issues.add(file, f"the settings of {name} are not an object, so they are ignored")
        else:
            kept[name] = settings
    return kept


def _envs_part(data: dict, file: str, issues: Issues) -> Dict[str, str]:
    """Read `envs`: each name with its text value. Anything else is reported and left out."""
    value = data.get("envs", {})
    if not isinstance(value, dict):
        issues.add(file, "envs is not an object, so it is ignored")
        return {}
    kept: Dict[str, str] = {}
    for name, text in value.items():
        if not isinstance(text, str):
            issues.add(file, f"env {name} is not text, so it is ignored")
        else:
            kept[name] = text
    return kept


def _secret_envs_part(data: dict, file: str, issues: Issues) -> Tuple[List[str], bool]:
    """Read `secret_envs` of a shared or a `.local/` file: the names, and whether every env counts as a secret."""
    if "secret_envs" not in data:
        return [], False
    value = data["secret_envs"]
    if not isinstance(value, list) or not all(isinstance(name, str) for name in value):
        issues.add(file, "secret_envs is not a list of texts, so every env counts as a secret")
        return [], True
    return list(value), False


def _read_settings_file(file: str, local: bool, engine_owned: bool, issues: Issues) -> Optional[SettingsFile]:
    """Read one `module-config.json`, or give None when it is missing or unusable."""
    data = _read_object_file(file, "module config", issues)
    if data is None:
        return None
    secret_envs, every_env_secret = _secret_envs_part(data, file, issues)
    return SettingsFile(
        file=file,
        local=local,
        engine_owned=engine_owned,
        modules=_modules_part(data, file, issues),
        envs=_envs_part(data, file, issues),
        secret_envs=secret_envs,
        every_env_secret=every_env_secret,
    )


def _profile_folders(chain: List[ProfileFile], project_profile: Optional[ProfileFile]) -> List[str]:
    """List the folders whose files apply, from the engine's own profile to the project's profile."""
    folders = [profile.folder for profile in chain]
    if project_profile is not None:
        folders.append(project_profile.folder)
    return folders


# CORE - LOAD ORDER ---------------------------------------------------------------- #


def _skip_reason(raw: RawEntry, entries: List[LoadOrderEntry]) -> str:
    """Say why an entry that introduces a module was skipped by the load order, from the list it was laid over."""
    if raw.path is None:
        return REASON_NO_PATH
    if os.path.isfile(os.path.join(raw.path, MODULE_FILE_NAME)) and entry_with_path(entries, raw.path, raw.name) is not None:
        return REASON_SAME_PATH
    return REASON_NO_MODULE


def _lay_over_order_file(
    entries: List[LoadOrderEntry], order: LoadOrderFile, issues: Issues, skipped: List[SkippedEntry]
) -> List[LoadOrderEntry]:
    """Lay a file's entries over the list one at a time, recording each entry that the load order skips."""
    entries = _copy_entries(entries) if order.inherit else []
    for raw in order.entries:
        before = entries
        entries = lay_over_list(entries, LoadOrderFile(file=order.file, entries=[raw]), issues)
        if not raw.remove and all(entry.name != raw.name for entry in entries):
            skipped.append(SkippedEntry(raw.name, raw.path, order.file, _skip_reason(raw, before)))
    return entries


def _report_lost_engine_entries(order: LoadOrderFile, engine_names: List[str], issues: Issues) -> None:
    """Name, in one line, each entry of the engine's own profile that a list with `inherit: false` does not state."""
    stated = {raw.name for raw in order.entries if not raw.remove}
    lost = [name for name in engine_names if name not in stated]
    if lost:
        issues.add(
            order.file,
            f"inherit is false and the list lacks {', '.join(lost)} of the engine's own profile, which a later engine version may have added",
        )


def resolve_load_order(
    folders: List[str], home_folder: str, issues: Issues
) -> Tuple[List[LoadOrderEntry], List[SkippedEntry]]:
    """Lay each folder's `load-order.json`, then its `.local/` file, over the list, the first folder being the engine's own profile. Give the list and the skipped entries."""
    entries: List[LoadOrderEntry] = []
    skipped: List[SkippedEntry] = []
    engine_names: List[str] = []
    for position, folder in enumerate(folders):
        for file, _local in _profile_files(folder, LOAD_ORDER_FILE_NAME):
            order = read_load_order_file(file, home_folder, issues)
            if order is None:
                continue
            if position > 0 and not order.inherit:
                _report_lost_engine_entries(order, engine_names, issues)
            entries = _lay_over_order_file(entries, order, issues, skipped)
        if position == 0:
            engine_names = [entry.name for entry in entries]
    return entries, skipped


def load_modules(
    entries: List[LoadOrderEntry], engine_version: Version, issues: Issues
) -> Tuple[List[LoadedModule], List[SkippedEntry]]:
    """Give the modules that load, in order: each enabled entry with a usable `module.json`. Give the other entries as skipped."""
    modules: List[LoadedModule] = []
    skipped: List[SkippedEntry] = []
    for entry in entries:
        if not entry.enabled:
            skipped.append(SkippedEntry(entry.name, entry.path, entry.sources.get(FIELD_ENABLED, ""), REASON_OFF))
            continue
        declaration = read_declaration(Path(entry.path), engine_version, issues)
        if declaration is None:
            skipped.append(SkippedEntry(entry.name, entry.path, os.path.join(entry.path, MODULE_FILE_NAME), REASON_UNREADABLE))
            continue
        modules.append(LoadedModule(name=entry.name, folder=entry.path, declaration=declaration, entry=entry))
    return modules, skipped


# CORE - SETTINGS ---------------------------------------------------------------- #


def read_settings_files(folders: List[str], issues: Issues) -> List[SettingsFile]:
    """Read each folder's `module-config.json`, then its `.local/` file, in order. The first folder is the engine's own profile."""
    files: List[SettingsFile] = []
    for position, folder in enumerate(folders):
        for file, local in _profile_files(folder, MODULE_CONFIG_FILE_NAME):
            settings_file = _read_settings_file(file, local, position == 0, issues)
            if settings_file is not None:
                files.append(settings_file)
    return files


def _report_unknown_settings(module: LoadedModule, layer: dict, file: str, issues: Issues) -> None:
    """Report each top-level setting that the module's `options` lack."""
    for key in layer:
        if key not in module.declaration.options:
            issues.add(file, f"{module.name}: the setting {key} is not an option of the module")


def resolve_settings(module: LoadedModule, files: List[SettingsFile], issues: Issues) -> None:
    """Merge a module's settings in place: its defaults, then each file's `modules.<entry name>` in order."""
    defaults_file = os.path.join(module.folder, MODULE_FILE_NAME)
    lay_over(module.settings, module.setting_sources, copy.deepcopy(module.declaration.options), defaults_file)
    for settings_file in files:
        layer = settings_file.modules.get(module.name)
        if layer is None:
            continue
        _report_unknown_settings(module, layer, settings_file.file, issues)
        lay_over(module.settings, module.setting_sources, layer, settings_file.file)


def report_settings_without_module(modules: List[LoadedModule], files: List[SettingsFile], issues: Issues) -> None:
    """Report settings for an entry that does not load, except those that the engine's own profile states."""
    loaded = {module.name for module in modules}
    for settings_file in files:
        if settings_file.engine_owned:
            continue
        for name in settings_file.modules:
            if name not in loaded:
                issues.add(settings_file.file, f"settings for {name}, which does not load, are ignored")


# CORE - ENVS ---------------------------------------------------------------- #


def _secret_names(files: List[SettingsFile], names: List[str]) -> FrozenSet[str]:
    """Join the secret names of every file, shared or local. An unusable list makes every env a secret."""
    secrets = {name for settings_file in files for name in settings_file.secret_envs}
    if any(settings_file.every_env_secret for settings_file in files):
        secrets.update(names)
    return frozenset(secrets)


def _report_shared_secrets(files: List[SettingsFile], secrets: FrozenSet[str], issues: Issues) -> None:
    """Report each secret env whose value a shared file states."""
    for settings_file in files:
        if settings_file.local:
            continue
        for name in settings_file.envs:
            if name in secrets:
                issues.add(
                    settings_file.file,
                    f"env {name} is a secret stated in a shared file: secrets belong in {LOCAL_FOLDER_NAME}/{MODULE_CONFIG_FILE_NAME}",
                )


def resolve_envs(files: List[SettingsFile], issues: Issues) -> ResolvedEnvs:
    """Merge the `envs` of every file in order, and mark the secrets that any file names."""
    values: Dict[str, str] = {}
    sources: Dict[str, str] = {}
    for settings_file in files:
        lay_over(values, sources, settings_file.envs, settings_file.file)
    secrets = _secret_names(files, list(values))
    _report_shared_secrets(files, secrets, issues)
    return ResolvedEnvs(values=values, sources=sources, secrets=secrets)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def _read_project_profile(project_folder: Optional[str], home_folder: str, issues: Issues) -> Optional[ProfileFile]:
    """Read a project's profile when one is given. Its `extends` is never followed."""
    if project_folder is None:
        return None
    return read_profile_file(project_folder, home_folder, issues)


def resolve_profile(
    launched_folder: str,
    project_folder: Optional[str],
    stock_folder: str,
    home_folder: str,
    engine_version: Version,
    issues: Issues,
) -> ResolvedProfile:
    """Resolve a launched profile, with a project's profile laid over it last when one is given."""
    chain = read_chain(launched_folder, stock_folder, home_folder, issues)
    project_profile = _read_project_profile(project_folder, home_folder, issues)
    folders = _profile_folders(chain, project_profile)

    # Load Order //

    entries, order_skipped = resolve_load_order(folders, home_folder, issues)
    modules, load_skipped = load_modules(entries, engine_version, issues)

    # Settings //

    settings_files = read_settings_files(folders, issues)
    for module in modules:
        resolve_settings(module, settings_files, issues)
    report_settings_without_module(modules, settings_files, issues)

    return ResolvedProfile(
        profile=chain[-1],
        chain=chain,
        project_profile=project_profile,
        entries=entries,
        modules=modules,
        skipped=order_skipped + load_skipped,
        envs=resolve_envs(settings_files, issues),
    )


def resolve_profile_folder(profile_folder: str, project_folder: Optional[str], engine_root: str, home_folder: str, issues: Issues) -> ResolvedProfile:
    """Resolve the profile of a folder under an engine's root, with a project's profile laid over it when given. Raises ProfileFolderError when the folder has no profile file or the engine's version file is unusable."""
    if not os.path.isfile(os.path.join(profile_folder, PROFILE_FILE_NAME)):
        raise ProfileFolderError(f"{profile_folder} has no {PROFILE_FILE_NAME}, so it is no profile")
    try:
        engine_version = read_engine_version(engine_root)
    except ValueError as error:
        raise ProfileFolderError(str(error)) from error
    return resolve_profile(profile_folder, project_folder, stock_profile_folder_of(engine_root), home_folder, engine_version, issues)
