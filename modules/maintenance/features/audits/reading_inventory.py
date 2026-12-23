"""The inventory of the judged part of an audit of a module or of the engine: its packs of evidence with the audit items that judge them, as the arguments of a script choose them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.content.gather import handled_content_types
from baseline.features.entry.script_session import ScriptSessionError, script_engine_root
from lib.documents.documents import read_json_document
from lib.files.files import render_json_object, write_whole
from lib.forms.audit_items import TARGET_ENGINE, TARGET_FIELD, TARGET_MODULE, audit_items_of, read_audit_items
from lib.forms.worker_tiers import WORKER_TIERS
from lib.names.names import path_key

from .audit_context import AuditContext
from .collectors import EVERYTHING, PACK_NAMES, Evidence, settings_places
from .items import inventory_items, unchecked_items
from .packs import make_inventory_of_packs
from .runner_settings import KEPT_RUNS_OPTION, READER_ROLE, TIERS_OPTION, TIMEOUT_OPTION, audit_limits, audit_options, count_problems, tier_problems
from .session import OWN_MODULE_FOLDER, AuditSession, own_data_folder, own_settings, read_session
from .target import AuditTarget, add_target_arguments, choose_target
from .verdict_store import read_store, set_aside_line, store_file

# HELPERS ---------------------------------------------------------------- #


def add_reading_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the arguments that choose what is judged, with which items, which packs, and by which tier, which `chosen_inventory` reads."""
    add_target_arguments(parser)
    parser.add_argument("--pack", action="append", help="hand out only the packs of this name; it can be given several times")
    parser.add_argument("--everything", action="store_true", help=f"add the pack {EVERYTHING}, which holds every line of the target's documents, code, and JSON files, tests included and fixtures left out")
    parser.add_argument("--tier", choices=WORKER_TIERS, help="the tier of the readers, in place of the one of the options")
    parser.add_argument("--items", help="a file in the form of audit/items.json, whose items replace those that judge the target")


def _judging(target: AuditTarget, items: Sequence[dict]) -> List[dict]:
    """Give the items without those for the other kind of target."""
    kind = TARGET_ENGINE if target.is_engine else TARGET_MODULE
    return [item for item in items if item.get(TARGET_FIELD, kind) == kind]


def items_for(target: AuditTarget, items: Sequence[dict], source: str) -> List[dict]:
    """Give the judged items of one source as the inventory lists them, without those for the other kind of target."""
    return inventory_items(_judging(target, items), source)


def unchecked_for(target: AuditTarget, sources: Mapping[str, Path]) -> List[dict]:
    """Give the items of the sources that nobody checks, with their reasons, without those for the other kind of target."""
    return [item for key, folder in sources.items() for item in unchecked_items(_judging(target, read_audit_items(folder)[0]), key)]


def item_sources(session: Optional[AuditSession], target: AuditTarget) -> Dict[str, Path]:
    """Give the modules whose audit items judge a target, each folder by its key: this module, then for a module, itself, each loaded module that handles a content-type it has content of, and each loaded agent module for whose brand it has an agent settings document."""
    sources = {path_key(OWN_MODULE_FOLDER): OWN_MODULE_FOLDER}
    if target.is_engine:
        return sources
    sources[target.key] = target.folder
    for key, folder in session.module_folders if session is not None else ():
        if settings_places(folder, target.folder):
            sources[key] = folder
    for content_type in handled_content_types(session.resolved.modules).values() if session is not None else ():
        if (target.folder / content_type.path).exists():
            sources[content_type.handler] = content_type.handler_folder
    return sources


def write_inventory(inventory: dict, out: Optional[Path]) -> None:
    """Write an inventory as JSON to the file given, or to standard output when none is."""
    text = render_json_object(inventory)
    if out is None:
        sys.stdout.write(text)
    else:
        write_whole(Path(out), text)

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


def make_pack_inventory(folder: Optional[str], root: Optional[str], items_file: Optional[str], environ: Mapping[str, str], names: Optional[Sequence[str]] = None, with_everything: bool = False, tier: Optional[str] = None) -> Tuple[Optional[dict], List[str]]:
    """Build the inventory of packs for the module or the engine chosen, in the session of the environment, of the packs named or of all but the full read, for the tier given or the one of the options, giving it with a line for each unusable limit, each item or planted pair left out, and for a store of verdicts that was moved aside, or None and why it cannot be built."""
    settings = own_settings(environ)
    session, session_problem = read_session(environ)
    target, target_problem = choose_target(folder, root, environ)
    unknown = [f"{name} is no pack: the packs are {', '.join(PACK_NAMES)}" for name in names or () if name not in PACK_NAMES]
    limits, limit_problems = audit_limits(session.resolved.limits, session.resolved.limit_defaults) if session else (None, [])
    problems = [line for line in (session_problem, target_problem, *count_problems(settings, [KEPT_RUNS_OPTION]), *tier_problems(settings), *unknown) if line]
    if problems or session is None or target is None:
        return None, problems
    if items_file:
        items, left_out = file_items(Path(items_file), target)
        sources = {path_key(place): place for place in [Path(items_file).resolve().parent.parent]}
    else:
        items, left_out = target_items(session, target)
        sources = item_sources(session, target)
    if items is None or (left_out and target.is_engine and not items_file):
        return None, left_out
    options = audit_options(settings)
    engine_root = target.folder if target.is_engine else Path(script_engine_root(environ, root)).resolve()
    modules = AuditContext(target, engine_root, session, options[TIMEOUT_OPTION]).known_modules
    try:
        data_folder = own_data_folder(session.places)
    except ScriptSessionError as error:
        return None, [str(error)]
    store = read_store(store_file(data_folder, target.folder, Path(items_file) if items_file else None))
    evidence = Evidence(target, engine_root, modules, session, store, limits)
    inventory, more = make_inventory_of_packs(evidence, items, sources, tier or options[TIERS_OPTION][READER_ROLE], names, with_everything or EVERYTHING in (names or ()))
    notes = [set_aside_line(store.set_aside)] if store.set_aside else []
    return {**inventory, "kept_runs": options[KEPT_RUNS_OPTION], "unchecked": unchecked_for(target, sources)}, [*limit_problems, *notes, *left_out, *more]


def chosen_inventory(arguments: argparse.Namespace, environ: Mapping[str, str]) -> Tuple[Optional[dict], List[str]]:
    """Build the inventory that the arguments of a script choose."""
    return make_pack_inventory(arguments.folder, arguments.root, arguments.items, environ, arguments.pack, arguments.everything, arguments.tier)
