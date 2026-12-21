"""Which checks run: the option `each` decides for a check it names, else the check's own `enabled`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

# CORE - CHECK SELECTION ---------------------------------------------------------------- #


def is_enabled(name: str, fields: Dict[str, Any], each: Dict[str, Any]) -> bool:
    """Tell whether a check runs: `each` decides when it names the check with true or false, else the check's own `enabled`, where missing means enabled."""
    chosen = each.get(name)
    if isinstance(chosen, bool):
        return chosen
    return fields.get("enabled") is not False


def problems_in_each(names: Iterable[str], each: Dict[str, Any]) -> List[Tuple[str, str]]:
    """List the problems of `each` as pairs of its key and the problem: a key that names no check."""
    known = set(names)
    return [(key, "names no check") for key in each if key not in known]
