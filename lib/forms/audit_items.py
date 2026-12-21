"""The form of the items of an audit: a module's `audit/items.json`, a list of questions that a reader answers with evidence."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.forms.handed import text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_ITEMS_FILE = Path("audit") / "items.json"
AUDIT_ITEM_FIELDS = ("name", "question", "evidence")

# CORE - AUDIT ITEMS ---------------------------------------------------------------- #


def build_audit_item(name: str, question: str, evidence: str) -> dict:
    """Build one item of an audit: its name, the question it asks, and the evidence that answers it."""
    return {"name": name, "question": question, "evidence": evidence}


def audit_item_problem(value: Any) -> Optional[str]:
    """Return what is wrong with one item of an audit, or None."""
    return text_fields_problem(value, AUDIT_ITEM_FIELDS)


def audit_items_of(value: Any) -> Tuple[List[dict], List[str]]:
    """Give the items of a list that are in the form of an item, each with only its fields, and one problem for each item that is not or for a value that is no list."""
    if not isinstance(value, list):
        return [], ["the audit items are not a list"]
    items: List[dict] = []
    problems: List[str] = []
    for position, item in enumerate(value, start=1):
        problem = audit_item_problem(item)
        if problem:
            problems.append(f"audit item {position}: {problem}")
        else:
            items.append({field: item[field] for field in AUDIT_ITEM_FIELDS})
    return items, problems


def read_audit_items(module_folder: Path) -> Tuple[List[dict], List[str]]:
    """Read the items of a module's audit, giving none and no problem when the module has no items file."""
    path = Path(module_folder) / AUDIT_ITEMS_FILE
    if not path.is_file():
        return [], []
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [], [f"{AUDIT_ITEMS_FILE.as_posix()} cannot be read: {error}"]
    return audit_items_of(value)
