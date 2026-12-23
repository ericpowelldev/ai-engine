"""The form of the items of an audit: a module's `audit/items.json`, a list of what is checked. An item is of one kind: a scripted audit judges it, a reader answers its question with evidence, or it states why nothing checks it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Mapping, Optional, Tuple

from lib.forms.audit_folder import AUDIT_FOLDER, entries_in_form, read_audit_file
from lib.forms.handed import optional_text_problem, text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_ITEMS_FILE = AUDIT_FOLDER / "items.json"
AUDIT_ITEM_NAME = "audit item"
NAME_FIELD = "name"

# The bold lead of the principle that the item guards.
PRINCIPLE_FIELD = "principle"

# The pack of evidence that a judged item is answered from, which only a judged item states. One without it is answered from the default pack.
PACK_FIELD = "pack"
DEFAULT_PACK = "content"

# The optional field of a judged item whose question has its reader open something beyond the piece, and what it can name. A change of what is named asks the question again.
OPENS_FIELD = "opens"
OPENS_VALUES = ("amended", "called", "callers", "catchers", "engine_glossary", "engine_principles", "forms", "item_tests", "maintained", "module_glossaries", "module_texts", "named", "naming_tests", "options", "resembled", "shown_files")

# The kinds of item, each with the fields that an item of the kind states.
SCRIPTED = "scripted"
JUDGED = "judged"
UNCHECKED = "unchecked"
KIND_FIELDS = {SCRIPTED: ("audit",), JUDGED: ("question", "evidence"), UNCHECKED: ("unchecked",)}

# The optional field of an item that judges only a module or only the engine. An item without it judges both.
TARGET_FIELD = "target"
TARGET_MODULE = "module"
TARGET_ENGINE = "engine"
TARGETS = (TARGET_ENGINE, TARGET_MODULE)

JUDGED_ITEM_FIELDS = (NAME_FIELD, *KIND_FIELDS[JUDGED], PACK_FIELD, PRINCIPLE_FIELD, OPENS_FIELD)
AUDIT_ITEM_FIELDS = (*JUDGED_ITEM_FIELDS, *KIND_FIELDS[SCRIPTED], *KIND_FIELDS[UNCHECKED], TARGET_FIELD)

# CORE - AUDIT ITEMS ---------------------------------------------------------------- #


def item_kinds(item: Mapping[str, Any]) -> List[str]:
    """List the kinds whose fields an item states. An item in the form has exactly one."""
    return [kind for kind, fields in KIND_FIELDS.items() if any(field in item for field in fields)]


def _opens_problem(value: Any, kind: str) -> Optional[str]:
    """Return what is wrong with the `opens` of an item of a kind, or None."""
    if kind != JUDGED:
        return f"the item states {OPENS_FIELD}, which only a {JUDGED} item has"
    if not isinstance(value, list) or not value or not all(name in OPENS_VALUES for name in value):
        return f"{OPENS_FIELD} must be a list of some of {', '.join(OPENS_VALUES)}"
    return None


def audit_item_problem(value: Any) -> Optional[str]:
    """Return what is wrong with one item of an audit, or None."""
    problem = text_fields_problem(value, (NAME_FIELD,))
    if problem:
        return problem
    kinds = item_kinds(value)
    if len(kinds) != 1:
        stated = f"is {' and '.join(kinds)}" if kinds else "has no kind"
        return f"the item {stated}, and an item is exactly one of {', '.join(KIND_FIELDS)}"
    problem = text_fields_problem(value, KIND_FIELDS[kinds[0]])
    if problem:
        return problem
    if PACK_FIELD in value and kinds[0] != JUDGED:
        return f"the item states a {PACK_FIELD}, which only a {JUDGED} item has"
    for field in (PACK_FIELD, PRINCIPLE_FIELD):
        problem = optional_text_problem(value, field)
        if problem:
            return problem
    if OPENS_FIELD in value:
        problem = _opens_problem(value[OPENS_FIELD], kinds[0])
        if problem:
            return problem
    if value.get(TARGET_FIELD, TARGET_MODULE) not in TARGETS:
        return f"{TARGET_FIELD} must be one of {', '.join(TARGETS)}"
    return None


def audit_items_of(value: Any) -> Tuple[List[dict], List[str]]:
    """Give the items of a list that are in the form of an item, each with only its fields, and one problem for each item that is not or for a value that is no list."""
    return entries_in_form(value, AUDIT_ITEM_NAME, AUDIT_ITEM_FIELDS, audit_item_problem)


def read_audit_items(module_folder: Path) -> Tuple[List[dict], List[str]]:
    """Read the items of a module's audit, giving none and no problem when the module has no items file."""
    return read_audit_file(module_folder, AUDIT_ITEMS_FILE, audit_items_of)
