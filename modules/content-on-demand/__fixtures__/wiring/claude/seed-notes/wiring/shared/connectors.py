"""Connectors file of a fixture module that hands two pieces loaded on demand: one with file patterns, one without."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece

# CONSTANTS ---------------------------------------------------------------- #

CATALOGUING_PATTERNS = ("catalogue/**/*.csv",)

# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_pieces(context) -> None:
    """Hand the notes on cataloguing, loaded for the files of the catalogue, and the notes on swap days, loaded by their description alone."""
    context.handoffs.hand(ON_DEMAND_PIECE, build_on_demand_piece("cataloguing", "notes", "Write the variety on every packet.", "How returned seeds are catalogued.", CATALOGUING_PATTERNS))
    context.handoffs.hand(ON_DEMAND_PIECE, build_on_demand_piece("swap-days", "notes", "Set the tables by variety.", "How a swap day runs."))


# EXPORTS ---------------------------------------------------------------- #

HAND = [hand_pieces]
