"""Hand connector: hands the name of the instruction file of a project for Claude."""

# IMPORTS ---------------------------------------------------------------- #

from ..shared.report_parts import INSTRUCTION_FILES_HANDOFF

# CONSTANTS ---------------------------------------------------------------- #

INSTRUCTION_FILE_NAME = "CLAUDE.md"

# CORE - HAND CONNECTORS ---------------------------------------------------------------- #


def hand_instruction_files(context) -> None:
    """Hand the name of the instruction file that Claude reads at the root of a project."""
    context.handoffs.hand(INSTRUCTION_FILES_HANDOFF, {"name": INSTRUCTION_FILE_NAME})
