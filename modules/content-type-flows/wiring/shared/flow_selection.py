"""Which routed flows and guides of a flow a wiring hands, the names they are handed by, and a group of keys per brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Iterable, List

from baseline.content.entry import Entry
from baseline.content.route import MAIN_ROLE
from baseline.content.steps import document_text_name

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "flows"
FLOW_PROCEDURE_NAME = "flow-{flow}"

# HELPERS ---------------------------------------------------------------- #


def _allows(wiring: dict, key: str, wanted: str) -> bool:
    """Tell whether a routing list of a `wiring` group allows an item: a missing or empty list allows every item."""
    values = wiring.get(key) or []
    return wanted in values if values else True


# CORE - FLOW SELECTION ---------------------------------------------------------------- #


def flows_in_name_order(entries: Iterable[Entry]) -> List[Entry]:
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


def flow_procedure_name(entry: Entry) -> str:
    """Give the name of the procedure of a flow."""
    return FLOW_PROCEDURE_NAME.format(flow=entry.name)


def guide_name(entry: Entry, guide: dict) -> str:
    """Give the name that a guide of a flow is handed by: the flow's name and the guide's, joined by two hyphens, the name of the guide's text too."""
    return document_text_name(entry.name, guide["name"])
