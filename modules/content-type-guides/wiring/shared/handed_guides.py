"""Hand connector: each routed guide that goes to the main session is handed as a procedure (`by_name`, `manual`) or as a piece loaded on demand (`auto`), as brought by the module of the guide, its pointers to background documents written as their paths."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from baseline.content.entry import Entry
from lib.documents.pointers import rewrite_pointers
from lib.forms.on_demand_piece import ON_DEMAND_PIECE, build_on_demand_piece
from lib.forms.procedure import PROCEDURE, STARTED_BY_BOTH, STARTED_BY_USER, build_procedure

from .background_documents import pointers_of
from .guide_selection import CONTENT_TYPE, brand_keys_of, goes_to_main_session

# CONSTANTS ---------------------------------------------------------------- #

TRIGGER_AUTO = "auto"

# Who may start the procedure of a guide, by the guide's trigger.
STARTED_BY_OF_TRIGGER = {"by_name": STARTED_BY_BOTH, "manual": STARTED_BY_USER}

# HELPERS ---------------------------------------------------------------- #


def guide_body(entry: Entry, wired_folder: Path) -> str:
    """Give a guide's body with each pointer to a background document of its folder written as the document's path."""
    return rewrite_pointers(entry.fields["body"], pointers_of(entry, wired_folder))


def guide_procedure(entry: Entry, wired_folder: Path) -> dict:
    """Build the handed procedure of a guide started by name or by the architect, with its input, its groups of keys per brand, and the module that brought it."""
    fields = entry.fields
    return build_procedure(
        entry.name,
        fields["description"],
        STARTED_BY_OF_TRIGGER[fields["trigger"]],
        guide_body(entry, wired_folder),
        fields["input"] or None,
        brand_keys_of(entry),
        entry.module,
    )


def guide_piece(entry: Entry, wired_folder: Path) -> dict:
    """Build the handed piece loaded on demand of a guide that the agent loads by itself, with its input, its groups of keys per brand, and the module that brought it."""
    fields = entry.fields
    return build_on_demand_piece(
        entry.name,
        CONTENT_TYPE,
        guide_body(entry, wired_folder),
        fields["description"],
        entry.filetypes,
        fields["input"] or None,
        brand_keys_of(entry),
        entry.module,
    )


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_guides(context) -> None:
    """Hand each routed guide that goes to the main session, in load order."""
    wired_folder = context.writer.wired_folder
    for entry in context.content.get(CONTENT_TYPE, ()):
        if not goes_to_main_session(entry):
            continue
        if entry.fields["trigger"] == TRIGGER_AUTO:
            context.handoffs.hand(ON_DEMAND_PIECE, guide_piece(entry, wired_folder))
        else:
            context.handoffs.hand(PROCEDURE, guide_procedure(entry, wired_folder))
