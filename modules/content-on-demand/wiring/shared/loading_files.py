"""The pointers of content on demand and the files of loading on demand: the hand connector of the form `on_demand_pointers`, and the write connector of the line added to each prompt and of the pieces file that the guard reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from lib.files.python_file import load_python_file
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, build_on_demand_pointers

from .loading_options import FILE_POINTERS, GUARD, POINTER_LINE, PROMPT_LINE, PROMPT_LINE_TEXT, context_options

# CONSTANTS ---------------------------------------------------------------- #

PIECES_MODULE_FILE = Path(__file__).resolve().parents[2] / "utils" / "loading" / "pieces.py"

# The files of the wired folder, under a folder named for this module's entry.
PIECES_FILE_NAME = "pieces.json"
PROMPT_LINE_FILE_NAME = "prompt-line.txt"

# HELPERS ---------------------------------------------------------------- #


def _pieces_module():
    """Load the script folder's pieces file module, which owns the form of the pieces file."""
    return load_python_file(PIECES_MODULE_FILE, "content_on_demand_pieces")


def pieces_path(module: str) -> str:
    """Give the path of the pieces file in the wired folder."""
    return f"{module}/{PIECES_FILE_NAME}"


def prompt_line_path(module: str) -> str:
    """Give the path of the file of the line added to each prompt in the wired folder."""
    return f"{module}/{PROMPT_LINE_FILE_NAME}"


def guarded_pieces(on_demand) -> List[Tuple[str, Tuple[str, ...]]]:
    """Give the name and the file patterns of each piece loaded on demand that has file patterns, each name once, the first piece of a name kept."""
    found = {}
    for piece in on_demand:
        if piece.filetypes and piece.name not in found:
            found[piece.name] = tuple(piece.filetypes)
    return list(found.items())


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def hand_pointers(context) -> None:
    """Hand the pointers of content on demand: whether the files that point to a piece are written, and their line. This connector reports the issues of the options."""
    options = context_options(context, reports=True)
    context.handoffs.hand(ON_DEMAND_POINTERS, build_on_demand_pointers(options[FILE_POINTERS], options[POINTER_LINE]))


# CORE - WRITE CONNECTOR ---------------------------------------------------------------- #


def write_loading_files(context) -> None:
    """Write the line added to each prompt while it is on, and the pieces file while the guard is on. The line is read by a script, never loaded as content, so it states no load."""
    options = context_options(context)
    if options[PROMPT_LINE]:
        context.writer.write(prompt_line_path(context.module), options[PROMPT_LINE_TEXT].strip() + "\n")
    if options[GUARD]:
        context.writer.write(pieces_path(context.module), _pieces_module().render_pieces(guarded_pieces(context.contributions.on_demand)))
