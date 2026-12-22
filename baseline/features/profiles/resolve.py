"""Resolve a profile: its chain, a project's profile laid over it, the load order, the loaded modules with their settings, and the envs."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, List, Mapping, Optional, Tuple

from baseline.file_names import BASELINE_FOLDER_NAME, ENVS_FILE_NAME, LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME, stock_profile_folder_of
from baseline.features.issues.issues import Issues, module_text
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME, FEATURES_KEY, ModuleDeclaration, read_declaration
from baseline.features.modules.engine_version import Version, read_engine_version
from baseline.features.profiles.chain import read_chain
from baseline.features.profiles.load_order import FIELD_ENABLED, LoadOrderEntry, LoadOrderFile, baseline_entry, has_module, lay_over_list, read_load_order_file
from baseline.features.profiles.merge import lay_over
from baseline.features.profiles.profile_file import ProfileFile, read_profile_file
from lib.files.files import read_json_object_or_problem
from lib.names.names import path_key, real_path

# TYPES ---------------------------------------------------------------- #


class ProfileFolderError(Exception):
    """A folder that cannot be resolved as a profile, with the reason as its message."""


@dataclass(frozen=True)
class SkippedEntry:
    """An entry of the load order that does not load: its folder, the file that decides it, and why."""

    path: str
    file: str
    reason: str


@dataclass
class LoadedModule:
    """A module that loads: its module key (made from its folder's path), its folder, its declaration, its entry, its settings with the source of each value, and its label (the `name` of its `module.json`, or None)."""

    key: str
    folder: str
    declaration: ModuleDeclaration
    entry: LoadOrderEntry
    settings: dict = field(default_factory=dict)
    setting_sources: Dict[str, str] = field(default_factory=dict)
    label: Optional[str] = None

    @property
    def features(self) -> Dict[str, bool]:
        """Give each feature of the module with whether it is on under this profile, in the order its `module.json` lists them."""
        switches = self.settings.get(FEATURES_KEY, {})
        return {name: switches.get(name, on) for name, on in self.declaration.features.items()}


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
class EnvsFile:
    """One envs file, `envs.json`, as read, with whether it is a `.local/` file: its envs and the names of its secret envs."""

    file: str
    local: bool
    envs: Dict[str, str] = field(default_factory=dict)
    secret_envs: List[str] = field(default_factory=list)
    every_env_secret: bool = False


# CONSTANTS ---------------------------------------------------------------- #

REASON_OFF = "off"
REASON_NO_MODULE = f"its folder holds no {MODULE_FILE_NAME}"
REASON_UNREADABLE = f"its {MODULE_FILE_NAME} cannot be used"

# The source of an env's value that the real environment gives.
REAL_ENVIRONMENT_SOURCE = "the environment"

# HELPERS ---------------------------------------------------------------- #


def _profile_files(folder: str, file_name: str) -> List[Tuple[str, bool]]:
    """Give a profile's shared file of a name, then its `.local/` file, each with whether it is local."""
    return [(os.path.join(folder, file_name), False), (os.path.join(folder, LOCAL_FOLDER_NAME, file_name), True)]


def _read_object_file(file: str, label: str, issues: Issues) -> Optional[dict]:
    """Read a JSON object file: None when it is missing, or unusable (the last is reported)."""
    if not os.path.isfile(file):
        return None
    data, problem = read_json_object_or_problem(Path(file))
    if data is None:
        issues.add(file, f"the {label}: {problem}")
    return data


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


def _read_envs_file(file: str, local: bool, issues: Issues) -> Optional[EnvsFile]:
    """Read one envs file, `envs.json`, or give None when it is missing or unusable. A `modules` part is not read."""
    data = _read_object_file(file, "envs file", issues)
    if data is None:
        return None
    secret_envs, every_env_secret = _secret_envs_part(data, file, issues)
    return EnvsFile(file=file, local=local, envs=_envs_part(data, file, issues), secret_envs=secret_envs, every_env_secret=every_env_secret)


def _profile_folders(chain: List[ProfileFile], project_profile: Optional[ProfileFile]) -> List[str]:
    """List the folders whose files apply, from the engine's own profile to the project's profile."""
    folders = [profile.folder for profile in chain]
    if project_profile is not None:
        folders.append(project_profile.folder)
    return folders


# CORE - LOAD ORDER ---------------------------------------------------------------- #


def _lay_over_order_file(
    entries: List[LoadOrderEntry], order: LoadOrderFile, issues: Issues, skipped: List[SkippedEntry]
) -> List[LoadOrderEntry]:
    """Lay a file's entries over the list, recording each entry that the load order skips because its folder holds no `module.json`."""
    laid = lay_over_list(entries, order, issues)
    skipped.extend(SkippedEntry(raw.path, order.file, REASON_NO_MODULE) for raw in order.entries if not raw.remove and not has_module(raw.path))
    return laid


def _report_lost_engine_entries(order: LoadOrderFile, engine_paths: List[str], issues: Issues) -> None:
    """Name, in one line, the folder of each entry of the engine's own profile that a list with `inherit: false` does not state."""
    stated = {real_path(raw.path) for raw in order.entries if not raw.remove}
    lost = [path for path in engine_paths if real_path(path) not in stated]
    if lost:
        issues.add(
            order.file,
            f"inherit is false and the list lacks {', '.join(lost)} of the engine's own profile, which a later engine version may have added",
        )


def resolve_load_order(
    folders: List[str], home_folder: str, engine_root: str, issues: Issues
) -> Tuple[List[LoadOrderEntry], List[SkippedEntry]]:
    """Lay each folder's `load-order.json`, then its `.local/` file, over the list, which starts with the baseline, the first folder being the engine's own profile. Give the list and the skipped entries."""
    entries: List[LoadOrderEntry] = [baseline_entry(os.path.join(engine_root, BASELINE_FOLDER_NAME))]
    skipped: List[SkippedEntry] = []
    engine_paths: List[str] = []
    for position, folder in enumerate(folders):
        for file, _local in _profile_files(folder, LOAD_ORDER_FILE_NAME):
            order = read_load_order_file(file, home_folder, engine_root, issues)
            if order is None:
                continue
            if position > 0 and not order.inherit:
                _report_lost_engine_entries(order, engine_paths, issues)
            entries = _lay_over_order_file(entries, order, issues, skipped)
        if position == 0:
            engine_paths = [entry.path for entry in entries if not entry.is_baseline]
    return entries, skipped


def _report_unlisted_features(declaration: ModuleDeclaration, issues: Issues) -> None:
    """Report each folder of a module's `features/` that its `module.json` does not list, whose wiring never loads."""
    folder = declaration.folder / FEATURES_FOLDER_NAME
    if not folder.is_dir():
        return
    for item in sorted(folder.iterdir()):
        if item.is_dir() and not item.name.startswith((".", "_")) and item.name not in declaration.features:
            issues.add(f"module {module_text(declaration.folder, declaration.name)}", f"{FEATURES_FOLDER_NAME}/{item.name}/ is not listed in {FEATURES_KEY} of {MODULE_FILE_NAME}, so it does not load")


def load_modules(
    entries: List[LoadOrderEntry], engine_version: Version, issues: Issues
) -> Tuple[List[LoadedModule], List[SkippedEntry]]:
    """Give the modules that load, in order: each enabled entry with a usable `module.json`. Give the other entries as skipped."""
    modules: List[LoadedModule] = []
    skipped: List[SkippedEntry] = []
    for entry in entries:
        if not entry.enabled:
            skipped.append(SkippedEntry(entry.path, entry.sources.get(FIELD_ENABLED, ""), REASON_OFF))
            continue
        declaration = read_declaration(Path(entry.path), engine_version, issues)
        if declaration is None:
            skipped.append(SkippedEntry(entry.path, os.path.join(entry.path, MODULE_FILE_NAME), REASON_UNREADABLE))
            continue
        _report_unlisted_features(declaration, issues)
        modules.append(LoadedModule(key=path_key(entry.path), folder=entry.path, declaration=declaration, entry=entry, label=declaration.name or None))
    return modules, skipped


# CORE - SETTINGS ---------------------------------------------------------------- #


def read_envs_files(folders: List[str], issues: Issues) -> List[EnvsFile]:
    """Read each folder's envs file, `envs.json`, then its `.local/` file, in order. The first folder is the engine's own profile."""
    files: List[EnvsFile] = []
    for folder in folders:
        for file, local in _profile_files(folder, ENVS_FILE_NAME):
            envs_file = _read_envs_file(file, local, issues)
            if envs_file is not None:
                files.append(envs_file)
    return files


def _report_unknown_settings(module: LoadedModule, layer: dict, file: str, issues: Issues) -> None:
    """Report each top-level setting that the module's `options` lack."""
    for key in layer:
        if key not in module.declaration.options and key != FEATURES_KEY:
            issues.add(file, f"{module_text(module.folder, module.label)}: the setting {key} is not an option of the module")


def _usable_layer(module: LoadedModule, layer: dict, file: str, issues: Issues) -> dict:
    """Give a layer of settings without each feature switch that the module does not list or that is not true or false, reporting each. The baseline takes no switch."""
    if FEATURES_KEY not in layer:
        return layer
    source = module_text(module.folder, module.label)
    if module.entry.is_baseline:
        issues.add(file, f"{source}: the {FEATURES_KEY} of the baseline are fixed, so each stays on")
        return {key: value for key, value in layer.items() if key != FEATURES_KEY}
    switches = layer[FEATURES_KEY]
    if not isinstance(switches, dict):
        issues.add(file, f"{source}: {FEATURES_KEY} is not an object, so it is ignored")
        switches = {}
    kept = {}
    for name, on in switches.items():
        if name not in module.declaration.features:
            issues.add(file, f"{source}: {name} is not a feature of the module")
        elif not isinstance(on, bool):
            issues.add(file, f"{source}: the feature {name} is not true or false, so it is ignored")
        else:
            kept[name] = on
    return {**{key: value for key, value in layer.items() if key != FEATURES_KEY}, **({FEATURES_KEY: kept} if kept else {})}


def resolve_settings(module: LoadedModule, issues: Issues) -> None:
    """Merge a module's settings in place: its options and features as its `module.json` states them, then the `options` of each entry that reached its folder, in the order the files apply."""
    defaults_file = os.path.join(module.folder, MODULE_FILE_NAME)
    lay_over(module.settings, module.setting_sources, module.declaration.default_settings, defaults_file)
    for file, layer in module.entry.option_layers:
        _report_unknown_settings(module, layer, file, issues)
        lay_over(module.settings, module.setting_sources, _usable_layer(module, layer, file, issues), file)


# CORE - ENVS ---------------------------------------------------------------- #


def _secret_names(files: List[EnvsFile], names: List[str]) -> FrozenSet[str]:
    """Join the secret names of every file, shared or local. An unusable list makes every env a secret."""
    secrets = {name for envs_file in files for name in envs_file.secret_envs}
    if any(envs_file.every_env_secret for envs_file in files):
        secrets.update(names)
    return frozenset(secrets)


def _report_shared_secrets(files: List[EnvsFile], secrets: FrozenSet[str], issues: Issues) -> None:
    """Report each secret env whose value a shared file states."""
    for envs_file in files:
        if envs_file.local:
            continue
        for name in envs_file.envs:
            if name in secrets:
                issues.add(
                    envs_file.file,
                    f"env {name} is a secret stated in a shared file: secrets belong in {LOCAL_FOLDER_NAME}/{ENVS_FILE_NAME}",
                )


def _take_from_environment(values: Dict[str, str], sources: Dict[str, str], secrets: FrozenSet[str], environ: Mapping[str, str]) -> None:
    """Give each env that no file gives a value (an empty one, or a secret that no file states) the value of the real environment variable of that name, and leave out one that the real environment lacks too."""
    for name in sorted({name for name, value in values.items() if value == ""} | (set(secrets) - set(values))):
        real = environ.get(name, "")
        if real:
            values[name] = real
            sources[name] = REAL_ENVIRONMENT_SOURCE
        else:
            values.pop(name, None)
            sources.pop(name, None)


def resolve_envs(files: List[EnvsFile], issues: Issues, environ: Mapping[str, str]) -> ResolvedEnvs:
    """Merge the `envs` of every file in order, mark the secrets that any file names, and take from the real environment each env that no file gives a value."""
    values: Dict[str, str] = {}
    sources: Dict[str, str] = {}
    for envs_file in files:
        lay_over(values, sources, envs_file.envs, envs_file.file)
    secrets = _secret_names(files, list(values))
    _report_shared_secrets(files, secrets, issues)
    _take_from_environment(values, sources, secrets, environ)
    return ResolvedEnvs(values=values, sources=sources, secrets=secrets)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def _session_folders(
    launched_folder: str, project_folder: Optional[str], stock_folder: str, home_folder: str, engine_root: str, issues: Issues
) -> Tuple[List[ProfileFile], Optional[ProfileFile], List[str]]:
    """Read the chain of a launched profile and the project's profile when given, and give both with the folders whose files apply."""
    chain = read_chain(launched_folder, stock_folder, home_folder, engine_root, issues)
    project_profile = _read_project_profile(project_folder, home_folder, engine_root, issues)
    return chain, project_profile, _profile_folders(chain, project_profile)


def _check_profile_folder(profile_folder: str) -> None:
    """Raise ProfileFolderError when a folder has no profile file."""
    if not os.path.isfile(os.path.join(profile_folder, PROFILE_FILE_NAME)):
        raise ProfileFolderError(f"{profile_folder} has no {PROFILE_FILE_NAME}, so it is no profile")


def _read_project_profile(project_folder: Optional[str], home_folder: str, engine_root: str, issues: Issues) -> Optional[ProfileFile]:
    """Read a project's profile when one is given. Its `extends` is never followed."""
    if project_folder is None:
        return None
    return read_profile_file(project_folder, home_folder, engine_root, issues)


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
    chain, project_profile, folders = _session_folders(launched_folder, project_folder, stock_folder, home_folder, engine_root, issues)

    # Load Order //

    entries, order_skipped = resolve_load_order(folders, home_folder, engine_root, issues)
    modules, load_skipped = load_modules(entries, engine_version, issues)

    # Settings //

    for module in modules:
        resolve_settings(module, issues)
    envs_files = read_envs_files(folders, issues)

    return ResolvedProfile(
        profile=chain[-1],
        chain=chain,
        project_profile=project_profile,
        entries=entries,
        modules=modules,
        skipped=order_skipped + load_skipped,
        envs=resolve_envs(envs_files, issues, environ),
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


def resolve_profile_envs(profile_folder: str, project_folder: Optional[str], engine_root: str, home_folder: str, issues: Issues, *, environ: Mapping[str, str]) -> ResolvedEnvs:
    """Resolve only the envs of a profile, with a project's profile laid over it when given, reading no load order and no module. Raises ProfileFolderError when the folder has no profile file."""
    _check_profile_folder(profile_folder)
    _chain, _project, folders = _session_folders(profile_folder, project_folder, stock_profile_folder_of(engine_root), home_folder, engine_root, issues)
    return resolve_envs(read_envs_files(folders, issues), issues, environ)
