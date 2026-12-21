"""The form of the pointers of content on demand: whether pointer files are written, and the line each one holds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

ON_DEMAND_POINTERS = "on_demand_pointers"

# CORE - ON-DEMAND POINTERS ---------------------------------------------------------------- #


def build_on_demand_pointers(enabled: bool, line: str) -> dict:
    """Build the pointers of content on demand."""
    return {"enabled": enabled, "line": line}


def on_demand_pointers_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the pointers of content on demand, or None. The line may be empty only when the pointers are off."""
    if not isinstance(value, dict):
        return "the value is not an object"
    if not isinstance(value.get("enabled"), bool):
        return "the value's enabled is not true or false"
    if not isinstance(value.get("line"), str):
        return "the value's line is not a text"
    if value["enabled"] and not is_text(value["line"]):
        return "the value's line is empty while the pointers are on"
    return None
