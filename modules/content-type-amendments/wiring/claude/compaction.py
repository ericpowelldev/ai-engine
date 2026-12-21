"""Hand connector: hands the compaction text, the part of Claude's instruction file that Claude keeps when it compacts a session, as a piece of the always-on text whose content is an amendable part."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.forms.always_on_text import ALWAYS_ON_TEXT, always_on_text_problem, build_always_on_text

# CONSTANTS ---------------------------------------------------------------- #

# The piece's content-type, which is also the name that an amendment of the compaction text targets.
CONTENT_TYPE = "compaction"
PART_NAME = "Compaction"
PLACE_OPTION = "compaction_place"

# The heading under which Claude reads what to keep when it compacts a session.
HEADING = "## Compact Instructions"
COMPACTION_TEXT = (
    "When a session is compacted, the summary names the task in progress and its state, "
    "each decision made with its reason, the files changed, and each step still open."
)

# HELPERS ---------------------------------------------------------------- #


def compaction_piece_text() -> str:
    """Give the compaction text under its heading, the text marked as the amendable part `Compaction`."""
    return f"{HEADING}\n\n<!-- amendable: {PART_NAME} -->\n{COMPACTION_TEXT}\n<!-- /amendable -->"


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_compaction(context) -> None:
    """Hand the compaction text at the place that the option `compaction_place` sets, or report a place that is no whole number and hand nothing."""
    value = build_always_on_text(compaction_piece_text(), context.options.get(PLACE_OPTION), CONTENT_TYPE)
    if always_on_text_problem(value):
        context.issues.add(f"module {context.module}", f"the option {PLACE_OPTION} is not a whole number, so the compaction text is not handed")
        return
    context.handoffs.hand(ALWAYS_ON_TEXT, value)
