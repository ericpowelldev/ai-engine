"""Connectors file of a fixture module that records the handed pieces of the always-on text, for a test to read."""

# IMPORTS ---------------------------------------------------------------- #

from lib.files.files import render_json_object

# CONSTANTS ---------------------------------------------------------------- #

HANDED_FILE = "orchard/handed.json"

# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def record_always_on_pieces(context) -> None:
    """Write every value handed as a piece of the always-on text."""
    context.writer.write(HANDED_FILE, render_json_object({"pieces": context.handoffs.get("always_on_text")}))


# EXPORTS ---------------------------------------------------------------- #

LAST = [record_always_on_pieces]
