"""The temporary copy of what a module is built on: a profile that extends the session's, with a configuration of its own for the module when one is needed. The audits `validity` and `name_clashes` judge the module in it, and the script `wire-copy` wires it for real. Nothing outside the copy's folder is written."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import os
import platform
import re
import tempfile
from pathlib import Path
from typing import Iterator, List, Optional, Sequence

from baseline.features.issues.issues import Issues, module_texts
from baseline.features.launching.machine import machine_platform
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.profiles.brands import agent_brands
from baseline.features.profiles.resolve import LoadedModule, ResolvedProfile, inherited_and_own_names, resolve_profile_folder
from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    INHERITED_MODULES_MARK,
    PROFILE_CONFIGURATION_KEY,
    PROFILE_EXTENDS_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    PROFILE_NAME_KEY,
    stock_profile_folder_of,
)
from lib.audits.findings import Finding
from lib.files.files import render_json_object, write_whole
from lib.names.names import real_path

from .audit_context import AuditContext
from .content_names import defining_modules
from .declared import declared_object
from .session import AuditSession
from .target import AuditTarget

# CONSTANTS ---------------------------------------------------------------- #

NAME_CLASHES = "name_clashes"
VALIDITY = "validity"
COPY_PROFILE_NAME = "module-audit"
# The start of the short name that a copy gives the module.
COPY_MODULE_NAME = "audited-module"
NOT_LOADED = "the profile does not load the module, a project's load order leaving it out or its module.json being unusable, so it was not judged"
ONLY_WITH_EVERY_FEATURE = "(only with every feature of the module on)"

# HELPERS ---------------------------------------------------------------- #


def enabled_configuration(module: Path) -> dict:
    """Give the configuration that turns a module and each of its features on, which keeps the other options of a module that the profile names."""
    features = declared_object(module).get(FEATURES_KEY)
    switches = {name: True for name in features} if isinstance(features, dict) else {}
    return {"enabled": True, FEATURES_KEY: switches}


def every_feature_configuration(target: AuditTarget) -> Optional[dict]:
    """Give the copy's configuration that loads the module with every feature on, or None for the baseline, which every profile loads."""
    return None if target.folder.name == BASELINE_FOLDER_NAME else enabled_configuration(target.folder)


def profile_settings_configuration(modules: Sequence[LoadedModule], target: AuditTarget) -> Optional[dict]:
    """Give the copy's configuration that leaves a module that the profile loads as it is, which is none, and that turns one it does not load on with its own defaults."""
    if target.folder.name == BASELINE_FOLDER_NAME or any(module.key == target.key for module in modules):
        return None
    return {"enabled": True}


def session_brands(session: AuditSession) -> List[str]:
    """Give the brands of the agent modules that the session loads, else the session's own, or none."""
    return agent_brands(folder for _key, folder in session.module_folders) or [session.brand] * bool(session.brand)


def first_brand(session: AuditSession) -> str:
    """Give the first of the session's brands, or an empty text."""
    return next(iter(session_brands(session)), "")


def issue_lines(issues: Issues) -> List[str]:
    """Give each issue of a wiring as a line, `<source>: <message>`."""
    return [f"{issue.source}: {issue.message}" for issue in issues]


def lines_about(lines: Sequence[str], target: AuditTarget) -> List[str]:
    """Keep the issue lines that name the module, by its folder or its module key, and not a longer name that starts alike."""
    named = re.compile(rf"(?:{re.escape(str(target.folder))}|{re.escape(target.key)})(?![\w-])")
    return [line for line in lines if named.search(line)]


# CORE - COPY ---------------------------------------------------------------- #


def _copy_name(folder: str, session: AuditSession, engine_root: Path) -> str:
    """Give a short name that no profile under the copy, nor the session's project profile, gives a module."""
    taken = set(inherited_and_own_names(folder, session.home_folder, str(engine_root), Issues(), os.environ))
    project = session.resolved.project_profile
    taken.update(project.modules if project is not None else ())
    name, number = COPY_MODULE_NAME, 1
    while name in taken:
        number += 1
        name = f"{COPY_MODULE_NAME}-{number}"
    return name


def resolve_copy(folder: str, session: AuditSession, engine_root: Path, project_profile_folder: Optional[str]) -> ResolvedProfile:
    """Resolve a copy's profile, with the project profile given laid over it."""
    return resolve_profile_folder(folder, project_profile_folder, str(engine_root), session.home_folder, Issues(), environ=os.environ)


def set_copy_module(folder: str, module: Path, configuration: Optional[dict], session: AuditSession, engine_root: Path) -> None:
    """Write a copy's profile with the module and configuration given, or with nothing of its own when there is no configuration. The module gets a short name, and a place last in the load order only when the profiles beneath have none for it."""
    file = Path(folder) / PROFILE_FILE_NAME
    profile = {PROFILE_NAME_KEY: COPY_PROFILE_NAME, PROFILE_EXTENDS_KEY: session.places.profile_folder}
    write_whole(file, render_json_object(profile))
    if configuration is None:
        return
    listed = {real_path(named.path) for named in resolve_copy(folder, session, engine_root, None).entries}
    name = _copy_name(folder, session, engine_root)
    profile[PROFILE_MODULES_KEY] = {name: str(module)}
    if real_path(module) not in listed:
        profile[PROFILE_LOAD_ORDER_KEY] = [INHERITED_MODULES_MARK, name]
    profile[PROFILE_CONFIGURATION_KEY] = {name: configuration}
    write_whole(file, render_json_object(profile))


@contextlib.contextmanager
def copy_profile(session: AuditSession, engine_root: Path, module: Optional[Path] = None, configuration: Optional[dict] = None) -> Iterator[str]:
    """Write a temporary profile that extends the session's profile, with the module and configuration given, give its folder, and remove it at the end."""
    with tempfile.TemporaryDirectory(prefix=f"{COPY_PROFILE_NAME}-") as temporary:
        folder = Path(os.path.realpath(temporary)) / COPY_PROFILE_NAME
        set_copy_module(str(folder), module, configuration, session, engine_root)
        yield str(folder)


def wire_copy(folder: str, session: AuditSession, engine_root: str, brand: str, *, project_profile_folder: Optional[str] = None, dry_run: bool = False) -> WireProfileResult:
    """Wire a copy for a brand, which writes only inside the copy's folder, or nothing in a dry run. Raises ValueError for a copy that cannot be wired."""
    return wire_profile(
        folder,
        brand,
        engine_root=engine_root,
        stock_profile_folder=stock_profile_folder_of(engine_root),
        home_folder=session.home_folder,
        platform=machine_platform(platform.system()),
        environ=os.environ,
        project_profile_folder=project_profile_folder,
        dry_run=dry_run,
    )


# CORE - AUDITS ---------------------------------------------------------------- #


def find_validity(context: AuditContext) -> List[Finding]:
    """Report each issue about the module in a dry run of the wiring of all that it is built on, for each brand of the session: with the profile's settings, and then each issue that only every feature of the module adds. A brand that cannot be wired is reported too."""
    session, brands = context.session, session_brands(context.session)
    if not brands:
        return [Finding(VALIDITY, "", 0, "the session has no brand, so the module was not wired")]
    project = session.places.project_profile_folder
    target = context.target
    configurations = (profile_settings_configuration(session.resolved.modules, target), every_feature_configuration(target))
    failures: List[str] = []
    as_set: List[str] = []
    all_on: List[str] = []
    with copy_profile(session, context.engine_root) as folder:
        for brand in brands:
            try:
                for configuration, lines in zip(configurations, (as_set, all_on)):
                    set_copy_module(folder, target.folder, configuration, session, context.engine_root)
                    result = wire_copy(folder, session, str(context.engine_root), brand, project_profile_folder=project, dry_run=True)
                    lines.extend(lines_about(issue_lines(result.issues), target))
                    loaded = resolve_copy(folder, session, context.engine_root, project).modules
                    if target.folder.name != BASELINE_FOLDER_NAME and target.key not in {module.key for module in loaded}:
                        failures.append(NOT_LOADED)
            except ValueError as error:
                failures.append(f"the module cannot be wired for {brand}: {error}")
    added = [f"{line} {ONLY_WITH_EVERY_FEATURE}" for line in all_on if line not in as_set]
    return [Finding(VALIDITY, "", 0, issue) for issue in dict.fromkeys((*failures, *as_set, *added))]


def find_name_clashes(context: AuditContext) -> List[Finding]:
    """Report each name of the module's content that another module defines too, for the same content-type."""
    own = context.target.key
    session = context.session
    with copy_profile(session, context.engine_root, context.target.folder, every_feature_configuration(context.target)) as folder:
        modules = resolve_copy(folder, session, context.engine_root, session.places.project_profile_folder).modules
        defined = defining_modules(modules)
    texts = module_texts(modules)
    return [
        Finding(NAME_CLASHES, "", 0, f"the {kind} entry {name} is also defined by {', '.join(texts[key] for key in sorted(keys - {own}))}")
        for (kind, name), keys in sorted(defined.items())
        if own in keys and len(keys) > 1
    ]
