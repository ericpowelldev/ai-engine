"""The names that modules define: each procedure document, and each entry of every content-type that the session's profile handles, by the module that brings it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence, Tuple

from baseline.content.gather import ContentType, handled_content_types, handler_limits
from baseline.content.validator import load_validator, run_validator
from baseline.contributions.procedures import DOCUMENT_SUFFIX, PROCEDURES_FOLDER_NAME
from lib.files.python_file import load_python_file

audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
AuditTarget = audit_session.AuditTarget
ModuleSession = audit_session.ModuleSession
module_folders = audit_session.module_folders

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Definition:
    """One name a module defines: the kind (a content-type's name, or the procedures' kind), the name, the module's name, and its fields."""

    kind: str
    name: str
    module: str
    fields: dict


# CONSTANTS ---------------------------------------------------------------- #

PROCEDURE_KIND = PROCEDURES_FOLDER_NAME

# HELPERS ---------------------------------------------------------------- #


def _content_items(folder: Path, content_type: ContentType) -> List[Path]:
    """List the items of a content-type in one module's folder, in name order: a path that names a file is its one item."""
    place = Path(folder) / content_type.path
    if place.is_file():
        return [place]
    if not place.is_dir():
        return []
    return sorted((item for item in place.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def procedure_definitions(name: str, folder: Path) -> List[Definition]:
    """List the procedure documents of one module, each named by its file."""
    place = Path(folder) / PROCEDURES_FOLDER_NAME
    if not place.is_dir():
        return []
    return [Definition(PROCEDURE_KIND, path.stem, name, {}) for path in sorted(place.iterdir()) if path.is_file() and path.suffix == DOCUMENT_SUFFIX]


def entry_definitions(content_type: ContentType, modules: Sequence[Tuple[str, Path]], limits: dict) -> List[Definition]:
    """Run a content-type's validator on the items of each module in order, giving the entries each brings. A validator that cannot load gives none."""
    function, _problem = load_validator(content_type.handler_folder / content_type.validator)
    if function is None:
        return []
    found: List[Definition] = []
    for name, folder in modules:
        for item in _content_items(folder, content_type):
            entries, _problems = run_validator(function, item, dict(limits))
            found.extend(Definition(content_type.name, entry["name"], name, entry["fields"]) for entry in entries)
    return found


def audited_modules(session: ModuleSession, target: AuditTarget) -> List[Tuple[str, Path]]:
    """List the session's loaded modules in load order, with the audited module last when the profile does not load it."""
    modules = module_folders(session)
    if not any(folder.resolve() == target.folder for _name, folder in modules):
        modules.append((target.name, target.folder))
    return modules


# CORE - DEFINITIONS ---------------------------------------------------------------- #


def list_definitions(session: ModuleSession, modules: Sequence[Tuple[str, Path]]) -> List[Definition]:
    """List every name that the modules define: their procedures, then the entries of each content-type that the session's profile handles."""
    loaded = session.resolved.modules
    limits = handler_limits(loaded)
    found = [definition for name, folder in modules for definition in procedure_definitions(name, folder)]
    for content_type in handled_content_types(loaded).values():
        found.extend(entry_definitions(content_type, modules, limits(content_type.name)))
    return found
