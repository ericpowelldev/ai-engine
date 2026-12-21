"""Connectors file of a fixture module: it hands the metadata of three entries, one of them not in the form."""

# IMPORTS ---------------------------------------------------------------- #

from lib.forms.entry_metadata import ENTRY_METADATA, build_entry_metadata

# CONSTANTS ---------------------------------------------------------------- #

# An entry whose impact is low and whose probation ended long ago, unconfirmed.
LOW_AND_ENDED = build_entry_metadata("recipes", "proof-twice", "rule", {"impact": 1, "date": "2000-01-01"})
# An entry that nothing flags.
CONFIRMED = build_entry_metadata("recipes", "rest-the-dough", "rule", {"impact": 9, "date": "2000-01-01", "confirmed": "2000-06-01"})
NOT_IN_FORM = {"content_type": "recipes", "name": "salt-early"}

# CORE - METADATA ---------------------------------------------------------------- #


def hand_metadata(context) -> None:
    """Hand, as offers, the metadata of the three entries."""
    for value in (LOW_AND_ENDED, CONFIRMED, NOT_IN_FORM):
        context.handoffs.hand(ENTRY_METADATA, dict(value), offer=True)


HAND = [hand_metadata]
