"""The audit items as the inventory lists them."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Iterable, List

from lib.forms.audit_items import JUDGED, JUDGED_ITEM_FIELDS, NAME_FIELD, UNCHECKED, item_kinds

# HELPERS ---------------------------------------------------------------- #


def item_id(source: str, name: str) -> str:
    """Give the id of an audit item: the module that brings it, and its name."""
    return f"{source}:{name}"


def inventory_items(items: Iterable[dict], source: str) -> List[dict]:
    """Give the judged audit items of one source as the inventory lists them: an `id`, each field of a judged item that the item states, and the `source`."""
    judged = [item for item in items if item_kinds(item) == [JUDGED]]
    return [{"id": item_id(source, item[NAME_FIELD]), **{field: item[field] for field in JUDGED_ITEM_FIELDS if field in item}, "source": source} for item in judged]


def unchecked_items(items: Iterable[dict], source: str) -> List[dict]:
    """Give the audit items of one source that nobody checks: an `id`, and the reason under `unchecked`."""
    return [{"id": item_id(source, item[NAME_FIELD]), UNCHECKED: item[UNCHECKED]} for item in items if item_kinds(item) == [UNCHECKED]]
