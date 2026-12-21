"""Which checks run: the option `each` decides for a check it names, else the check's own `enabled`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

# CORE - CHECK SELECTION ---------------------------------------------------------------- #


def config_key(name: str) -> str:
    """Turn a check's name into its key in `each`: a key of a module's settings has underscores in place of hyphens."""
    return name.replace("-", "_")


def is_enabled(name: str, fields: Dict[str, Any], each: Dict[str, Any]) -> bool:
    """Tell whether a check runs: `each` decides when it names the check with true or false, else the check's own `enabled`, where missing means enabled."""
    chosen = each.get(config_key(name))
    if isinstance(chosen, bool):
        return chosen
    return fields.get("enabled") is not False


def problems_in_each(names: Iterable[str], each: Dict[str, Any]) -> List[Tuple[str, str]]:
    """List the problems of `each` as pairs of its key and the problem: a key that names no check, and a value that is not true or false."""
    known = {config_key(name) for name in names}
    problems = []
    for key, value in each.items():
        if key not in known:
            problems.append((key, "names no check"))
        elif not isinstance(value, bool):
            problems.append((key, "must be true or false"))
    return problems
