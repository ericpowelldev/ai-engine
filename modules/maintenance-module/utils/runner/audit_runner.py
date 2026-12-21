"""The audit items that judge a module, read from its own `audit/items.json` and from the items of each module that handles a content-type it brings, or from an items file given."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from baseline.content.gather import handled_content_types
from lib.audits.inventory import inventory_items
from lib.documents.documents import read_json_document
from lib.files.python_file import load_python_file
from lib.forms.audit_items import audit_items_of, read_audit_items

AUDITS_FOLDER = Path(__file__).resolve().parents[1] / "audits"
audit_session = load_python_file(AUDITS_FOLDER / "audit_session.py", once=True)
AuditTarget = audit_session.AuditTarget
ModuleSession = audit_session.ModuleSession
declared_object = audit_session.declared_object

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_FOLDER = "content"
AREA_CHARS_OPTION = "area_chars"

# HELPERS ---------------------------------------------------------------- #


def content_type_folders(folder: Path) -> List[str]:
    """List the folders of a module's `content/`, each the place of one content-type."""
    content = Path(folder) / CONTENT_FOLDER
    if not content.is_dir():
        return []
    return sorted(entry.name for entry in content.iterdir() if entry.is_dir() and not entry.name.startswith("."))


def handler_sources(session: Optional[ModuleSession], folder: Path) -> List[Tuple[str, Path]]:
    """List, by entry name and folder, the loaded modules that handle the content-types whose place the module has a folder for."""
    if session is None:
        return []
    places = {f"{CONTENT_FOLDER}/{name}" for name in content_type_folders(folder)}
    sources: List[Tuple[str, Path]] = []
    for content_type in handled_content_types(session.resolved.modules).values():
        if content_type.path.rstrip("/") in places and content_type.handler not in (name for name, _folder in sources):
            sources.append((content_type.handler, content_type.handler_folder))
    return sources


# CORE - ITEMS ---------------------------------------------------------------- #


def module_items(session: Optional[ModuleSession], target: AuditTarget) -> List[dict]:
    """Give the items that judge a module, as the inventory lists them: its own, then those of each module that handles a content-type it brings, each source once. An item not in the form is left out."""
    items = inventory_items(read_audit_items(target.folder)[0], target.name)
    for name, folder in handler_sources(session, target.folder):
        if name != target.name:
            items.extend(inventory_items(read_audit_items(folder)[0], name))
    return items


def items_file_source(path: Path) -> str:
    """Name the source of an items file: the name in the `module.json` of the folder that holds its `audit/` folder, else that folder's name."""
    folder = Path(path).resolve().parent.parent
    name = declared_object(folder).get("name")
    return name if isinstance(name, str) and name else folder.name


def file_items(path: Path) -> Tuple[Optional[List[dict]], str]:
    """Give the items of a file in the form of `audit/items.json`, as the inventory lists them, or None and the problem when it holds no list."""
    value, problem = read_json_document(Path(path))
    if problem:
        return None, f"{path} {problem}"
    if not isinstance(value, list):
        return None, f"{path} does not hold a list of audit items"
    items, _problems = audit_items_of(value)
    return inventory_items(items, items_file_source(path)), ""
