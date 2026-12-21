"""The checks of an audit runner's settings once they are given as values: the counts, such as the size of an area, and the worker tier of each role. The option names are the caller's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping

from lib.forms.worker_tiers import worker_tier_problem
from lib.options.number_checks import is_count

# CORE - ARGUMENTS ---------------------------------------------------------------- #


def count_argument(text: str) -> int:
    """Read a whole number above zero from the command line, raising ValueError for any other text, as an argument type."""
    value = int(text)
    if value < 1:
        raise ValueError(text)
    return value


# CORE - SETTINGS ---------------------------------------------------------------- #


def count_problems(settings: Mapping[str, Any], options: Iterable[str]) -> List[str]:
    """Give a line for each option that is no whole number above zero."""
    return [f"the option {name} is not a whole number above zero" for name in options if not is_count(settings.get(name), 1)]


def tier_problems(settings: Mapping[str, Any], option: str, roles: Iterable[str]) -> List[str]:
    """Give a line for each role whose tier, under the option's object, names no worker tier."""
    tiers = settings.get(option)
    if not isinstance(tiers, dict):
        return [f"the option {option} is not an object"]
    return [f"the option {option}.{role}: {problem}" for role in roles for problem in [worker_tier_problem(tiers.get(role))] if problem]


def default_sources(defaults: Mapping[str, Any], source: str, prefix: str = "") -> Dict[str, str]:
    """Give each dotted path of a module's defaults the source given, an object with keys standing for its paths and not for itself."""
    sources: Dict[str, str] = {}
    for key, value in defaults.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict) and value:
            sources.update(default_sources(value, source, f"{path}."))
        else:
            sources[path] = source
    return sources
