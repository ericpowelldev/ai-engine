"""Which routed guides a wiring hands: those that go to the main session."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from baseline.content.entry import Entry, for_role
from baseline.content.route import MAIN_ROLE

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "guides"

# CORE - GUIDE SELECTION ---------------------------------------------------------------- #


def goes_to_main_session(entry: Entry) -> bool:
    """Tell whether a guide goes to the main session: it names no role, or names the main session's role."""
    return bool(for_role([entry], MAIN_ROLE))
