"""Route entries by their routing fields (the `wiring` lists and the file patterns), and check that those fields hold known items."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Iterable, List, Mapping, Optional

from baseline.content.entry import FILETYPES_KEY, WIRING_KEY, Entry
from lib.documents.routing import filetype_problem, wiring_problem

if TYPE_CHECKING:
    from baseline.content.gather import ContentType

# CONSTANTS ---------------------------------------------------------------- #

AGENT_ROLES = ("main", "workers")
PLATFORMS = ("linux", "mac", "windows")

# HELPERS ---------------------------------------------------------------- #


def _allowed(values: List[str], wanted: str) -> bool:
    """Tell whether a missing or empty list, or a list that holds the wanted item, allows it."""
    return not values or wanted in values


def _wiring_group_problem(group: object, known_brands: Iterable[str]) -> Optional[str]:
    """Return what is wrong with a `wiring` group: its form, or an item that no list knows."""
    known = {"agent_brands": tuple(known_brands), "agent_roles": AGENT_ROLES, "platforms": PLATFORMS}
    problem = wiring_problem(group, tuple(known))
    if problem:
        return problem
    for key, items in known.items():
        for item in group.get(key, []):
            if item not in items:
                return f"wiring {key} has an unknown item: {item}"
    return None


def _filetypes_problem(patterns: object) -> Optional[str]:
    """Return what is wrong with a list of file patterns, or None."""
    if not isinstance(patterns, list) or not all(isinstance(item, str) and item for item in patterns):
        return f"{FILETYPES_KEY} must be a list of text"
    for pattern in patterns:
        problem = filetype_problem(pattern)
        if problem:
            return problem
    return None


# CORE - ENTRY ROUTING ---------------------------------------------------------------- #


def routing_problem(fields: dict, known_brands: Iterable[str]) -> Optional[str]:
    """Return what is wrong with the routing fields of an entry's fields, or None when they are absent or valid."""
    if WIRING_KEY in fields:
        problem = _wiring_group_problem(fields[WIRING_KEY], known_brands)
        if problem:
            return problem
    if FILETYPES_KEY in fields:
        return _filetypes_problem(fields[FILETYPES_KEY])
    return None


def is_routed(entry: Entry, brand: str, platform: str) -> bool:
    """Tell whether an entry goes to a brand of agent on a platform, whatever its roles."""
    return _allowed(entry.agent_brands, brand) and _allowed(entry.platforms, platform)


def routed_entries(content_types: Mapping[str, "ContentType"], brand: str, platform: str) -> Dict[str, List[Entry]]:
    """Return the routed entries per content-type name, each list in load order."""
    return {
        name: [entry for entry in content_type.entries.values() if is_routed(entry, brand, platform)]
        for name, content_type in content_types.items()
    }
