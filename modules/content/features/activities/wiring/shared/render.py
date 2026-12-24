"""Renders an entry of an activity as markdown: a heading with its name, then one line for each of its texts."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Sequence

from baseline.features.content.entry import Entry

from ...validate import KINDS

# CONSTANTS ---------------------------------------------------------------- #

ENTRY_HEADING = "##"

# CORE - RENDERING ---------------------------------------------------------------- #


def render_entry(entry: Entry) -> str:
    """Render one entry: its heading, then each text that it has, after the text's name. Its `wiring` is never rendered."""
    fields = entry.fields
    lines = [f"- {name.capitalize()}: {fields[name]}" for name in KINDS[fields["kind"]]["texts"] if name in fields]
    return "\n\n".join((f"{ENTRY_HEADING} {entry.name}", "\n".join(lines)))


def render_entries(entries: Sequence[Entry]) -> str:
    """Render entries one after another, in the order given."""
    return "\n\n".join(render_entry(entry) for entry in entries)
