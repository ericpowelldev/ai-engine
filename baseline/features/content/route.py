"""Route entries by their routing fields (the `wiring` lists and the file patterns), and check that those fields hold known items."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Iterable, List, Mapping, Optional

from baseline.features.content.entry import Entry
from baseline.features.launching.machine import LINUX, MAC, WINDOWS
from lib.documents.routing import FILETYPES_KEY, WIRING_KEY, filetypes_problem, wiring_problem

if TYPE_CHECKING:
    from baseline.features.content.gather import ContentType

# CONSTANTS ---------------------------------------------------------------- #

AGENT_ROLES = ("main", "workers")
MAIN_ROLE, WORKERS_ROLE = AGENT_ROLES
PLATFORMS = (LINUX, MAC, WINDOWS)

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


# CORE - ENTRY ROUTING ---------------------------------------------------------------- #


def routing_problem(fields: dict, known_brands: Iterable[str]) -> Optional[str]:
    """Return what is wrong with the routing fields of an entry's fields, or None when they are absent or valid."""
    if WIRING_KEY in fields:
        problem = _wiring_group_problem(fields[WIRING_KEY], known_brands)
        if problem:
            return problem
    if FILETYPES_KEY in fields:
        return filetypes_problem(fields[FILETYPES_KEY])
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
