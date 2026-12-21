"""Write connector: writes the always-on text as `CLAUDE.md`, the instruction file that Claude reads in every session, with each piece of the text measured apart."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List

from baseline.contributions.collect import ALWAYS_ON_TEXT_TYPE
from baseline.wired_folder.writer import PART_ALWAYS_ON, Load

# CONSTANTS ---------------------------------------------------------------- #

INSTRUCTION_FILE = "CLAUDE.md"

# HELPERS ---------------------------------------------------------------- #


def always_on_loads(context) -> List[Load]:
    """Give one always-on load per piece of the always-on text, counted to the module that brought it, under its content-type or the always-on text's when it states none, and named the same."""
    loads = []
    for piece in context.contributions.always_on_pieces:
        content_type = piece.content_type or ALWAYS_ON_TEXT_TYPE
        loads.append(Load(content_type, PART_ALWAYS_ON, piece.module, text=piece.text, name=content_type))
    return loads


# CORE - ALWAYS-ON FILE ---------------------------------------------------------------- #


def write_always_on(context) -> None:
    """Write the always-on text as the instruction file, each of its pieces a load. An empty text writes no file."""
    text = context.contributions.always_on.strip()
    if text:
        context.writer.write(INSTRUCTION_FILE, text + "\n", always_on_loads(context))
