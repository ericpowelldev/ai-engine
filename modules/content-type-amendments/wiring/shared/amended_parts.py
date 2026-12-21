"""The final text of an amendable part from the actions that amend it, and a text with its named parts amended."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Mapping, Sequence, Set, Tuple

from lib.documents.markers import amendable_parts, replace_amendable
from lib.files.python_file import load_python_file

validate = load_python_file(Path(__file__).resolve().parents[2] / "utils" / "amendments" / "validate.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

ACTION_ADDS = validate.ACTION_ADDS
ACTION_REMOVES = validate.ACTION_REMOVES
ACTION_REPLACES = validate.ACTION_REPLACES
PART_SEPARATOR = "\n\n"

# CORE - AMENDED PARTS ---------------------------------------------------------------- #


def final_text(original: str, actions: Sequence[Mapping[str, str]]) -> str:
    """Work out a part's final text by taking its actions in load order from the part's own text: a replacement sets it, a removal empties it, and an addition appends to it."""
    text = original.strip()
    for item in actions:
        action = item["action"]
        if action == ACTION_REPLACES:
            text = item["text"].strip()
        elif action == ACTION_REMOVES:
            text = ""
        elif action == ACTION_ADDS:
            text = PART_SEPARATOR.join(part for part in (text, item["text"].strip()) if part)
    return text


def amend_parts(text: str, parts: Mapping[str, Sequence[Mapping[str, str]]]) -> Tuple[str, Set[str]]:
    """Write the final text of each named part between its markers, the markers staying, and give the text with the names of the parts it marks. A part's original text is the text of its first marked stretch."""
    marked: Set[str] = set()
    for name, actions in parts.items():
        found = [part for part in amendable_parts(text)[0] if part.name == name]
        if not found:
            continue
        marked.add(name)
        original = text[found[0].text_start : found[0].text_end].strip()
        text, _has_part = replace_amendable(text, name, final_text(original, actions))
    return text, marked
