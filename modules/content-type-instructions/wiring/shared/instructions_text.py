"""Hand connector: hands the body of each instructions document of the last loaded module that brings any, as a piece of the always-on text, at the place that the option `place` sets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Sequence

from baseline.content.entry import Entry
from lib.forms.always_on_text import ALWAYS_ON_TEXT, build_always_on_text
from lib.options.number_checks import is_whole_number
from lib.options.settings_file import OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "instructions"
PLACE_OPTION = "place"

# The options of the module, each by its check.
OPTION_CHECKS = {PLACE_OPTION: OptionCheck(is_whole_number, "a whole number")}

# HELPERS ---------------------------------------------------------------- #


def last_module_entries(entries: Sequence[Entry]) -> List[Entry]:
    """Give the entries of the module that brings the last entry. The routed entries come in load order, and an entry that replaces one of the same name goes last, so that module is the last loaded module that brings any instructions."""
    if not entries:
        return []
    last = entries[-1].module
    return [entry for entry in entries if entry.module == last]


# CORE - INSTRUCTIONS TEXT ---------------------------------------------------------------- #


def hand_instructions(context) -> None:
    """Hand the body of each instructions document of the last loaded module that brings any, in load order. A place that is no whole number takes its default, with a wiring issue."""
    entries = last_module_entries(list(context.content.get(CONTENT_TYPE, ())))
    if not entries:
        return
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(context.issues.module_source(context.module_key), problem)
    for entry in entries:
        context.handoffs.hand(ALWAYS_ON_TEXT, build_always_on_text(entry.fields["body"], checked.values[PLACE_OPTION], CONTENT_TYPE, str(context.places.module_folders[entry.module])))
