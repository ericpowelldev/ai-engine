"""The place of a content-type in the always-on text, as the module's connectors read it: an option of the wrong form is a wiring issue and takes its default."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.options.number_checks import is_whole_number
from lib.options.settings_file import add_issue

# CONSTANTS ---------------------------------------------------------------- #

# The option that holds, by content-type, the place of its pieces in the always-on text.
PLACE_OPTION = "place"

# CORE - OPTIONS ---------------------------------------------------------------- #


def place_of(context, content_type: str) -> int:
    """Give the place of a content-type in the always-on text, its default with an issue when the option holds no whole number for it."""
    places = context.options.get(PLACE_OPTION)
    place = places.get(content_type) if isinstance(places, dict) else None
    if is_whole_number(place):
        return place
    add_issue(context, f"the option {PLACE_OPTION}.{content_type} is not a whole number, so its default applies")
    return context.option_defaults[PLACE_OPTION][content_type]
