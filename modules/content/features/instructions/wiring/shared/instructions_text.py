"""Hand and write connectors: hand the instructions documents of the last loaded module that brings any, each to the agent roles that it names: for the main session as pieces of the always-on text, at the place that the option `place.instructions` sets, and for workers as one part for a worker."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.features.content.entry import Entry, for_role
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.forms.worker_part import WORKER_PART, build_worker_part

from ....options import place_of

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "instructions"

# HELPERS ---------------------------------------------------------------- #


def last_module_entries(entries: Sequence[Entry]) -> List[Entry]:
    """Give the entries of the module that brings the last entry. The routed entries come in load order, and an entry that replaces one of the same name goes last, so that module is the last loaded module that brings any instructions."""
    if not entries:
        return []
    last = entries[-1].module
    return [entry for entry in entries if entry.module == last]


def entries_for(entries: Sequence[Entry], role: str) -> List[Entry]:
    """Give the documents in effect for an agent role: those of the last loaded module that brings any, whatever their roles, and of these the ones for the role."""
    return for_role(last_module_entries(entries), role)


# CORE - INSTRUCTIONS TEXT ---------------------------------------------------------------- #


def hand_instructions(context) -> None:
    """Hand the body of each document in effect for the main session as a piece of the always-on text, in load order."""
    entries = entries_for(context.content.get(CONTENT_TYPE, ()), MAIN_ROLE)
    if not entries:
        return
    place = place_of(context, CONTENT_TYPE)
    for entry in entries:
        context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(entry.fields["body"], place, CONTENT_TYPE, str(context.places.module_folders[entry.module])))


def hand_worker_instructions(context) -> None:
    """Hand the finished bodies of the documents in effect for workers as one part for a worker, in load order."""
    entries = entries_for(context.texts.content.get(CONTENT_TYPE, ()), WORKERS_ROLE)
    if entries:
        context.handoffs.hand(WORKER_PART, build_worker_part(CONTENT_TYPE, "\n\n".join(entry.fields["body"] for entry in entries)))
