"""Hand connector: hands the body of each routed instructions document as a piece of the always-on text, at the place that the option `place` sets."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.always_on_text import ALWAYS_ON_TEXT, always_on_text_problem, build_always_on_text

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "instructions"
PLACE_OPTION = "place"

# CORE - INSTRUCTIONS TEXT ---------------------------------------------------------------- #


def hand_instructions(context) -> None:
    """Hand each routed instructions document's body in load order, or report an option `place` that is no whole number and hand nothing."""
    entries = context.content.get(CONTENT_TYPE, ())
    if not entries:
        return
    place = context.options.get(PLACE_OPTION)
    for entry in entries:
        value = build_always_on_text(entry.fields["body"], place, CONTENT_TYPE, entry.module)
        problem = always_on_text_problem(value)
        if problem:
            context.issues.add(f"module {context.module}", f"the option {PLACE_OPTION} is not a whole number, so no instructions are handed")
            return
        context.handoffs.hand(ALWAYS_ON_TEXT, value)
