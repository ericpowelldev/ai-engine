"""The temporary copy of what a module is built on: a profile that extends the session's, with an entry of its own for the module when one is needed. The audits `validity` and `name_clashes` judge the module in it, and the script `wire-copy` wires it for real. Nothing outside the copy's folder is written."""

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
from baseline.features.profiles.resolve import LoadedModule, ResolvedProfile, resolve_profile_folder
from baseline.features.wiring.wire_profile import WireProfileResult, wire_profile
from baseline.file_names import BASELINE_FOLDER_NAME, LOAD_ORDER_FILE_NAME, LOAD_ORDER_MODULES_KEY, PROFILE_FILE_NAME, stock_profile_folder_of
from lib.audits.findings import Finding
from lib.files.files import render_json_object, write_whole

from .audit_context import AuditContext
from .content_names import defining_modules
from .declared import declared_object
from .session import AuditSession
from .target import AuditTarget

# CONSTANTS ---------------------------------------------------------------- #

NAME_CLASHES = "name_clashes"
VALIDITY = "validity"
COPY_PROFILE_NAME = "module-audit"
ONLY_WITH_EVERY_FEATURE = "(only with every feature of the module on)"

# HELPERS ---------------------------------------------------------------- #


def enabled_entry(module: Path) -> dict:
    """Give the entry of a load order that turns a module and each of its features on, which over a listed module keeps its other options and its place."""
    features = declared_object(module).get(FEATURES_KEY)
    switches = {name: True for name in features} if isinstance(features, dict) else {}
    return {"path": str(module), "enabled": True, "options": {FEATURES_KEY: switches}}


def every_feature_entry(target: AuditTarget) -> Optional[dict]:
    """Give the copy's entry that loads the module with every feature on, or None for the baseline, which every profile loads."""
    return None if target.folder.name == BASELINE_FOLDER_NAME else enabled_entry(target.folder)


def profile_settings_entry(modules: Sequence[LoadedModule], target: AuditTarget) -> Optional[dict]:
    """Give the copy's entry that leaves a module that the profile loads as it is, which is none, and that turns one it does not load on with its own defaults."""
    if target.folder.name == BASELINE_FOLDER_NAME or any(module.key == target.key for module in modules):
        return None
    return {"path": str(target.folder), "enabled": True}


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


def set_copy_entry(folder: str, entry: Optional[dict]) -> None:
    """Give a copy's profile the one entry of its own load order, or no load order."""
    load_order = Path(folder) / LOAD_ORDER_FILE_NAME
    if entry is None:
        load_order.unlink(missing_ok=True)
    else:
        write_whole(load_order, render_json_object({LOAD_ORDER_MODULES_KEY: [entry]}))


@contextlib.contextmanager
def copy_profile(session: AuditSession, entry: Optional[dict] = None) -> Iterator[str]:
    """Write a temporary profile that extends the session's profile, with the entry given, give its folder, and remove it at the end."""
    with tempfile.TemporaryDirectory(prefix=f"{COPY_PROFILE_NAME}-") as temporary:
        folder = Path(os.path.realpath(temporary)) / COPY_PROFILE_NAME
        write_whole(folder / PROFILE_FILE_NAME, render_json_object({"name": COPY_PROFILE_NAME, "extends": session.places.profile_folder}))
        set_copy_entry(str(folder), entry)
        yield str(folder)


def resolve_copy(folder: str, session: AuditSession, engine_root: Path, project_profile_folder: Optional[str]) -> ResolvedProfile:
    """Resolve a copy's profile, with the project profile given laid over it."""
    return resolve_profile_folder(folder, project_profile_folder, str(engine_root), session.home_folder, Issues(), environ=os.environ)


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
    entries = (profile_settings_entry(session.resolved.modules, context.target), every_feature_entry(context.target))
    failures: List[str] = []
    as_set: List[str] = []
    all_on: List[str] = []
    with copy_profile(session) as folder:
        for brand in brands:
            try:
                for entry, lines in zip(entries, (as_set, all_on)):
                    set_copy_entry(folder, entry)
                    result = wire_copy(folder, session, str(context.engine_root), brand, project_profile_folder=project, dry_run=True)
                    lines.extend(lines_about(issue_lines(result.issues), context.target))
            except ValueError as error:
                failures.append(f"the module cannot be wired for {brand}: {error}")
    added = [f"{line} {ONLY_WITH_EVERY_FEATURE}" for line in all_on if line not in as_set]
    return [Finding(VALIDITY, "", 0, issue) for issue in dict.fromkeys((*failures, *as_set, *added))]


def find_name_clashes(context: AuditContext) -> List[Finding]:
    """Report each name of the module's content that another module defines too, for the same content-type."""
    own = context.target.key
    session = context.session
    with copy_profile(session, every_feature_entry(context.target)) as folder:
        modules = resolve_copy(folder, session, context.engine_root, session.places.project_profile_folder).modules
        defined = defining_modules(modules)
    texts = module_texts(modules)
    return [
        Finding(NAME_CLASHES, "", 0, f"the {kind} entry {name} is also defined by {', '.join(texts[key] for key in sorted(keys - {own}))}")
        for (kind, name), keys in sorted(defined.items())
        if own in keys and len(keys) > 1
    ]
