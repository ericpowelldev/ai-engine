"""The inventory of the judged part of an audit: the files of a module or of the engine split into areas, each with the audit items that judge it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.content.gather import handled_content_types
from lib.audits.inventory import folder_inventory, inventory_items
from lib.documents.documents import read_json_document
from lib.forms.audit_items import TARGET_ENGINE, TARGET_FIELD, TARGET_MODULE, audit_items_of, read_audit_items
from lib.names.names import path_key

from .runner_settings import AREA_CHARS_OPTION, audit_options, count_problems
from .session import OWN_MODULE_FOLDER, AuditSession, own_settings, read_session
from .target import AuditTarget, choose_target

# HELPERS ---------------------------------------------------------------- #


def add_items_argument(parser: argparse.ArgumentParser) -> None:
    """Add the argument that names a file of audit items."""
    parser.add_argument("--items", help="a file in the form of audit/items.json, whose items replace those that judge the target")


def items_for(target: AuditTarget, items: Sequence[dict], source: str) -> List[dict]:
    """Give the items of one source as the inventory lists them, without those for the other kind of target."""
    kind = TARGET_ENGINE if target.is_engine else TARGET_MODULE
    return inventory_items((item for item in items if item.get(TARGET_FIELD, kind) == kind), source)


def item_sources(session: Optional[AuditSession], target: AuditTarget) -> Dict[str, Path]:
    """Give the modules whose audit items judge a target, each folder by its key: this module, then for a module, itself and each loaded module that handles a content-type it has content of."""
    sources = {path_key(OWN_MODULE_FOLDER): OWN_MODULE_FOLDER}
    if target.is_engine:
        return sources
    sources[target.key] = target.folder
    for content_type in handled_content_types(session.resolved.modules).values() if session is not None else ():
        if (target.folder / content_type.path).exists():
            sources[content_type.handler] = content_type.handler_folder
    return sources


# CORE - AUDIT ITEMS ---------------------------------------------------------------- #


def target_items(session: Optional[AuditSession], target: AuditTarget) -> Tuple[List[dict], List[str]]:
    """Give the items that judge a target, as the inventory lists them, with a line for each one that is not in the form and is left out."""
    items: List[dict] = []
    problems: List[str] = []
    for key, folder in item_sources(session, target).items():
        found, wrong = read_audit_items(folder)
        items.extend(items_for(target, found, key))
        problems.extend(f"{folder}: {problem}" for problem in wrong)
    return items, problems


def file_items(path: Path, target: AuditTarget) -> Tuple[Optional[List[dict]], List[str]]:
    """Give the items of a file in the form of `audit/items.json`, whose source is the module key of the folder that holds its `audit/` folder, with a line for each one left out, or None and the problem when it holds no list."""
    value, problem = read_json_document(path)
    if problem:
        return None, [f"{path} {problem}"]
    if not isinstance(value, list):
        return None, [f"{path} does not hold a list of audit items"]
    items, problems = audit_items_of(value)
    return items_for(target, items, path_key(path.resolve().parent.parent)), [f"{path}: {wrong}" for wrong in problems]


# CORE - INVENTORY ---------------------------------------------------------------- #


def make_inventory(folder: Optional[str], root: Optional[str], items_file: Optional[str], environ: Mapping[str, str]) -> Tuple[Optional[dict], List[str]]:
    """Build the inventory of the module or the engine chosen, giving it with a line for each audit item left out, or None and why it cannot be built. The engine is not read with some of its items missing."""
    settings = own_settings(environ)
    target, problem = choose_target(folder, root, environ)
    problems = [line for line in (problem, *count_problems(settings, [AREA_CHARS_OPTION])) if line]
    if problems:
        return None, problems
    if items_file:
        items, left_out = file_items(Path(items_file), target)
    else:
        items, left_out = target_items(read_session(environ)[0], target)
    if items is None or (left_out and target.is_engine and not items_file):
        return None, left_out
    return folder_inventory(target.folder, target.key, items, audit_options(settings)[AREA_CHARS_OPTION], target.left_out), left_out
