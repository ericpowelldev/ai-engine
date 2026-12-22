"""The `metadata` of an item of content: what is recorded about it for the people who judge it. The agent never receives it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from datetime import date
from typing import Any, Mapping, Optional

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

METADATA_FIELD = "metadata"

METADATA_DATES = ("date_created", "date_modified")
METADATA_TEXTS = ("enforced_by", "background")

# HELPERS ---------------------------------------------------------------- #


def _is_date(value: Any) -> bool:
    """Tell whether a value is a date written as year-month-day."""
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


# CORE - METADATA CHECK ---------------------------------------------------------------- #


def metadata_problem(holder: Mapping) -> Optional[str]:
    """Return the first thing wrong with the `metadata` that a holder has, or None, also when it has none. Dates in the year-month-day form compare in order as text."""
    if METADATA_FIELD not in holder:
        return None
    metadata = holder[METADATA_FIELD]
    if not isinstance(metadata, dict):
        return "metadata must be an object"
    unknown = sorted(set(metadata) - {*METADATA_DATES, *METADATA_TEXTS})
    if unknown:
        return f"metadata has an unknown field: {unknown[0]}"
    for field in METADATA_DATES:
        if not _is_date(metadata.get(field)):
            return f"metadata needs {field} as a date, year-month-day"
    if metadata["date_modified"] < metadata["date_created"]:
        return "metadata has a date_modified before its date_created"
    for field in METADATA_TEXTS:
        if field in metadata and not is_text(metadata[field]):
            return f"metadata {field} must be a text with something in it"
    return None
