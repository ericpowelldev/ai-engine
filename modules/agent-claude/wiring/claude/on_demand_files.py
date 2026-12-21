"""Write connector of the content loaded on demand: each piece is a skill of Claude, with its input and its keys for Claude as a procedure's skill has them, and while the pointers are on, a piece with file patterns also gets a rule file that points to the skill whenever Claude works on a matching file."""

# IMPORTS ---------------------------------------------------------------- #

import json
import re
from typing import Dict, List, Optional

from baseline.content.entry import entry_source
from baseline.contributions.collect import OnDemandPiece
from baseline.wired_folder.writer import PART_BODY, PART_DESCRIPTION, Load
from lib.forms.handed import handed_forms
from lib.forms.on_demand_pointers import ON_DEMAND_POINTERS, on_demand_pointers_problem

from .procedure_files import DESCRIPTION_KEY, INPUT_KEY, NAME_KEY, brand_key_values
from .skill_files import FRONTMATTER_FENCE, SKILL_PATH, frontmatter_text

# CONSTANTS ---------------------------------------------------------------- #

RULE_PATH = "rules/{name}.md"

# The pointer line of a rule file when no module hands the pointers.
DEFAULT_POINTER_LINE = "Before you work on this file, load {name}."
POINTER_NAME_MARKER = "{name}"

PIECE_NAME_FORM = re.compile(r"[A-Za-z0-9:_-]+")
UNSAFE_PATTERN_CHARACTERS = ("\t", "\n", "\r")

# HELPERS ---------------------------------------------------------------- #


def piece_problem(piece: OnDemandPiece) -> Optional[str]:
    """Return what keeps a piece from being written, or None."""
    if not PIECE_NAME_FORM.fullmatch(piece.name):
        return "has a name that is not letters, digits, colons, hyphens, and underscores, so it is not loaded on demand"
    if any(character in pattern for pattern in piece.filetypes for character in UNSAFE_PATTERN_CHARACTERS):
        return "has a file pattern with a tab or a line break, so it is not loaded on demand"
    return None


def skill_frontmatter_values(piece: OnDemandPiece) -> Dict[str, object]:
    """Give the frontmatter of a piece's skill in its order: its name, its description, its input, then its keys for Claude, a key for Claude replacing one of the same name."""
    values: Dict[str, object] = {NAME_KEY: piece.name, DESCRIPTION_KEY: piece.description}
    if piece.input is not None:
        values[INPUT_KEY] = piece.input
    values.update(brand_key_values(piece))
    return values


def skill_text(piece: OnDemandPiece) -> str:
    """Build the skill of a piece: its frontmatter, then its body."""
    return frontmatter_text(skill_frontmatter_values(piece)) + "\n\n" + piece.body.strip() + "\n"


def skill_loads(piece: OnDemandPiece) -> List[Load]:
    """Give the two measured loads of a piece's skill, each counted to the module that brought the piece: its description and its body."""
    return [
        Load(piece.content_type, PART_DESCRIPTION, piece.module, text=piece.description, name=piece.name),
        Load(piece.content_type, PART_BODY, piece.module, text=piece.body.strip(), name=piece.name),
    ]


def filled_pointer_line(piece: OnDemandPiece, pointer_line: str) -> str:
    """Give the pointer line with each `{name}` written as the piece's name."""
    return pointer_line.replace(POINTER_NAME_MARKER, piece.name)


def rule_text(piece: OnDemandPiece, pointer_line: str) -> str:
    """Build the rule file that points to a piece: its file patterns, quoted, in the frontmatter, and the filled pointer line."""
    paths = "\n".join(f"  - {json.dumps(pattern, ensure_ascii=False)}" for pattern in piece.filetypes)
    return f"{FRONTMATTER_FENCE}\npaths:\n{paths}\n{FRONTMATTER_FENCE}\n{filled_pointer_line(piece, pointer_line)}\n"


def rule_load(piece: OnDemandPiece, pointer_line: str) -> Load:
    """Give the measured load of a piece's rule file: its filled pointer line, a description load counted to the module that brought the piece."""
    return Load(piece.content_type, PART_DESCRIPTION, piece.module, text=filled_pointer_line(piece, pointer_line), name=piece.name)


def pointer_line_of(context) -> Optional[str]:
    """Give the pointer line from the last handed pointers in their form, None when they are off, or the default line when none are handed. Each handed value out of the form is an issue."""
    values, problems = handed_forms(context.handoffs, ON_DEMAND_POINTERS, on_demand_pointers_problem)
    for problem in problems:
        context.issues.add(f"module {context.module}", f"{problem}, so it is not used")
    if not values:
        return DEFAULT_POINTER_LINE
    pointers = values[-1]
    return pointers["line"] if pointers["enabled"] else None


def pieces_to_write(context) -> List[OnDemandPiece]:
    """List the pieces that can be written, each name once: a piece that cannot, or whose name an earlier piece has, is an issue."""
    kept: List[OnDemandPiece] = []
    names = set()
    for piece in context.contributions.on_demand:
        source = entry_source(piece.module, piece.content_type, piece.name)
        problem = piece_problem(piece)
        if problem is None and piece.name in names:
            problem = "has the name of an earlier piece loaded on demand, so it is not loaded on demand"
        if problem is not None:
            context.issues.add(source, problem)
            continue
        names.add(piece.name)
        kept.append(piece)
    return kept


# CORE - ON-DEMAND FILES ---------------------------------------------------------------- #


def write_on_demand(context) -> None:
    """Write each piece as a skill, its description and its body measured apart, and while the pointers are on, each piece with file patterns as a rule file."""
    pointer_line = pointer_line_of(context)
    for piece in pieces_to_write(context):
        context.writer.write(SKILL_PATH.format(name=piece.name), skill_text(piece), skill_loads(piece))
        if piece.filetypes and pointer_line is not None:
            context.writer.write(RULE_PATH.format(name=piece.name), rule_text(piece, pointer_line), rule_load(piece, pointer_line))
