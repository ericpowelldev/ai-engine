"""The flags of an entry from its metadata: an impact below the score it is admitted from, and a probation that has ended unconfirmed."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import datetime
from typing import Any, List, Mapping

from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

CONFIRMED_FIELD = "confirmed"
DATE_FIELD = "date"
IMPACT_FIELD = "impact"

# HELPERS ---------------------------------------------------------------- #


def _is_number(value: Any) -> bool:
    """Tell whether a value is a number that is not true or false."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_confirmed(metadata: Mapping[str, Any]) -> bool:
    """Tell whether the entry has a confirmed date written as year-month-day."""
    try:
        datetime.date.fromisoformat(metadata[CONFIRMED_FIELD])
    except (KeyError, TypeError, ValueError):
        return False
    return True


def entry_label(entry: Mapping[str, Any]) -> str:
    """Name an entry in a flag by its content-type, its kind, and its name."""
    return f"{entry['content_type']} {entry['kind']} {entry['name']}"


def _impact_flags(label: str, metadata: Mapping[str, Any], admit_from_impact: float) -> List[str]:
    """Flag an entry whose numeric impact is below the score it is admitted from."""
    impact = metadata.get(IMPACT_FIELD)
    if _is_number(impact) and impact < admit_from_impact:
        return [f"{label}: impact {impact} is below {admit_from_impact}, so it is a candidate for removal"]
    return []


def _probation_flags(label: str, metadata: Mapping[str, Any], probation_days: int, today: datetime.date) -> List[str]:
    """Flag an entry whose probation has ended unconfirmed, or one whose date cannot be read."""
    if DATE_FIELD not in metadata:
        return []
    try:
        added = datetime.date.fromisoformat(metadata[DATE_FIELD])
    except (TypeError, ValueError):
        return [f"{label}: the date {metadata[DATE_FIELD]!r} is not written as year-month-day, so its probation is not checked"]
    ends = added + datetime.timedelta(days=probation_days)
    if today >= ends and not _is_confirmed(metadata):
        return [f"{label}: its probation ended on {ends.isoformat()}: confirm it by setting its {CONFIRMED_FIELD} date in the metadata, or remove it"]
    return []


# CORE - FLAGS ---------------------------------------------------------------- #


def option_problems(options: Mapping[str, Any]) -> List[str]:
    """List every problem of the options of the module, or none when they can be used."""
    problems: List[str] = []
    if not is_count(options.get("probation_days")):
        problems.append("probation_days must be a whole number of days from zero")
    score = options.get("admit_from_impact")
    if not (_is_number(score) and score >= 0):
        problems.append("admit_from_impact must be a number from zero")
    return problems


def flags_of(entry: Mapping[str, Any], options: Mapping[str, Any], today: datetime.date) -> List[str]:
    """Give the flags of one entry in the form of an entry's metadata, each as the text of a wiring issue. A field the metadata lacks is never flagged."""
    label = entry_label(entry)
    metadata = entry["metadata"]
    return _impact_flags(label, metadata, options["admit_from_impact"]) + _probation_flags(label, metadata, options["probation_days"], today)
