"""The form of the metadata of an entry: the fields of an entry's `metadata`, with the content-type, the name, and the kind of the entry."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional

from lib.forms.handed import text_fields_problem

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_METADATA = "entry_metadata"
ENTRY_METADATA_FIELDS = ("content_type", "name", "kind")

# CORE - ENTRY METADATA ---------------------------------------------------------------- #


def build_entry_metadata(content_type: str, name: str, kind: str, metadata: Mapping[str, Any]) -> dict:
    """Build the metadata of an entry. The kind tells entries of one content-type apart, and is the content-type's own word for its entries when it has one kind."""
    return {"content_type": content_type, "name": name, "kind": kind, "metadata": dict(metadata)}


def entry_metadata_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the metadata of an entry, or None."""
    problem = text_fields_problem(value, ENTRY_METADATA_FIELDS)
    if problem:
        return problem
    return None if isinstance(value.get("metadata"), dict) else "the value's metadata is not an object"
