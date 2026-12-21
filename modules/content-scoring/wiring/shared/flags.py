"""The flags of an entry from its metadata: an impact below the score it is admitted from, and a probation that has ended unconfirmed."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import datetime
from typing import Any, List, Mapping

from lib.options.number_checks import is_count, is_number
from lib.options.settings_file import OptionCheck

# CONSTANTS ---------------------------------------------------------------- #

CONFIRMED_FIELD = "confirmed"
DATE_FIELD = "date"
IMPACT_FIELD = "impact"

# The options of the module, each by its check.
OPTION_CHECKS = {
    "probation_days": OptionCheck(is_count, "a whole number from zero"),
    "admit_from_impact": OptionCheck(lambda value: is_number(value) and value >= 0, "a number from zero"),
}

# HELPERS ---------------------------------------------------------------- #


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
    if is_number(impact) and impact < admit_from_impact:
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


def flags_of(entry: Mapping[str, Any], options: Mapping[str, Any], today: datetime.date) -> List[str]:
    """Give the flags of one entry in the form of an entry's metadata, each as the text of a wiring issue. A field the metadata lacks is never flagged."""
    label = entry_label(entry)
    metadata = entry["metadata"]
    return _impact_flags(label, metadata, options["admit_from_impact"]) + _probation_flags(label, metadata, options["probation_days"], today)
