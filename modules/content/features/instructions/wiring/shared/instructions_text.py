"""Hand connector: hands the body of each instructions document of the last loaded module that brings any, as a piece of the always-on text, at the place that the option `place.instructions` sets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.features.content.entry import Entry
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text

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


# CORE - INSTRUCTIONS TEXT ---------------------------------------------------------------- #


def hand_instructions(context) -> None:
    """Hand the body of each instructions document of the last loaded module that brings any, in load order."""
    entries = last_module_entries(list(context.content.get(CONTENT_TYPE, ())))
    if not entries:
        return
    place = place_of(context, CONTENT_TYPE)
    for entry in entries:
        context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(entry.fields["body"], place, CONTENT_TYPE, str(context.places.module_folders[entry.module])))
