"""The final text of an amendable part from the actions that amend it, and a text with its named parts amended."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Mapping, Sequence, Set, Tuple

from lib.documents.markers import amendable_parts, replace_amendable

# CONSTANTS ---------------------------------------------------------------- #

ACTION_ADDS = "adds"
ACTION_REMOVES = "removes"
ACTION_REPLACES = "replaces"
ACTIONS = (ACTION_ADDS, ACTION_REMOVES, ACTION_REPLACES)
PART_SEPARATOR = "\n\n"

# CORE - AMENDED PARTS ---------------------------------------------------------------- #


def final_text(original: str, actions: Sequence[Mapping[str, str]]) -> str:
    """Work out a part's final text from its actions in load order: the last replacement or the original, then every addition, or nothing after a last removal that follows every addition."""
    kinds = [item["action"] for item in actions]
    last = {kind: max((index for index, value in enumerate(kinds) if value == kind), default=-1) for kind in ACTIONS}
    if last[ACTION_REMOVES] > last[ACTION_ADDS]:
        return ""
    base = actions[last[ACTION_REPLACES]]["text"] if last[ACTION_REPLACES] >= 0 else original
    additions = [item["text"] for item in actions if item["action"] == ACTION_ADDS]
    return PART_SEPARATOR.join(text.strip() for text in [base, *additions] if text.strip())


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
