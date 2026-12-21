"""Which routed flows and guides of a flow a wiring hands, the names they are handed by, and a group of keys per brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Iterable, List

from baseline.content.entry import Entry

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "flows"
FLOW_PROCEDURE_NAME = "flow-{flow}"
GUIDE_NAME = "{flow}:{guide}"

# The role of the main session, the one that procedures and pieces loaded on demand are written for.
MAIN_ROLE = "main"

# The lists of a `wiring` group that route an entry. Every other key of the group is the group of keys for one brand.
ROUTING_LISTS = ("agent_roles", "agent_brands", "platforms")

# HELPERS ---------------------------------------------------------------- #


def _allows(wiring: dict, key: str, wanted: str) -> bool:
    """Tell whether a routing list of a `wiring` group allows an item: a missing or empty list allows every item."""
    values = wiring.get(key) or []
    return wanted in values if values else True


# CORE - FLOW SELECTION ---------------------------------------------------------------- #


def main_flows(entries: Iterable[Entry]) -> List[Entry]:
    """Give the routed flows in name order. A flow goes to the main session, so each routed flow is handed."""
    return sorted(entries, key=lambda entry: entry.name)


def handed_guides(entry: Entry, brand: str, platform: str) -> List[dict]:
    """Give the guides of a flow that go to the main session, the brand, and the platform of the wiring, in name order."""
    kept = [
        guide
        for guide in entry.fields["guides"]
        if _allows(guide["wiring"], "agent_roles", MAIN_ROLE) and _allows(guide["wiring"], "agent_brands", brand) and _allows(guide["wiring"], "platforms", platform)
    ]
    return sorted(kept, key=lambda guide: guide["name"])


def brand_keys_of(wiring: dict) -> dict:
    """Give the groups of keys per brand of a `wiring` group: each key that is no routing list."""
    return {key: dict(group) for key, group in wiring.items() if key not in ROUTING_LISTS}


def flow_procedure_name(entry: Entry) -> str:
    """Give the name of the procedure of a flow."""
    return FLOW_PROCEDURE_NAME.format(flow=entry.name)


def guide_name(entry: Entry, guide: dict) -> str:
    """Give the name that a guide of a flow is handed by: the flow's name and the guide's, joined by a colon."""
    return GUIDE_NAME.format(flow=entry.name, guide=guide["name"])
