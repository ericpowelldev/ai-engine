"""Which routed guides a wiring hands (those that go to the main session), and a guide's groups of keys per brand."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from baseline.content.entry import Entry

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "guides"

# The lists of a guide's `wiring` group that route it. Every other key of the group is the group of keys for one brand.
ROUTING_LISTS = ("agent_roles", "agent_brands", "platforms")

# The role of the main session, the one that procedures and pieces loaded on demand are written for.
MAIN_ROLE = "main"

# CORE - GUIDE SELECTION ---------------------------------------------------------------- #


def goes_to_main_session(entry: Entry) -> bool:
    """Tell whether a guide goes to the main session: it names no role, or names the main session's role."""
    return not entry.agent_roles or MAIN_ROLE in entry.agent_roles


def brand_keys_of(entry: Entry) -> dict:
    """Give a guide's groups of keys per brand: each key of its `wiring` group that is no routing list."""
    wiring = entry.fields.get("wiring", {})
    return {key: dict(group) for key, group in wiring.items() if key not in ROUTING_LISTS}
