"""The content step that applies the amendments of the loaded modules to the marked parts of the text that each names, and that knows how much they made each text longer and which of them changed no text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from types import MappingProxyType
from typing import Dict, Iterable, List, Mapping, Sequence, Set, Tuple

from baseline.features.amendments.validate import ACTION_ADDS, ACTION_REMOVES, AMENDMENTS_TYPE
from baseline.features.content.entry import Entry, entry_source
from lib.documents.markers import amendable_parts, replace_amendable

# CONSTANTS ---------------------------------------------------------------- #

PART_SEPARATOR = "\n\n"

# HELPERS ---------------------------------------------------------------- #


def final_text(original: str, sections: Sequence[dict]) -> str:
    """Work out a part's final text by taking its sections in load order from the part's own text: a replacement sets it, a removal empties it, and an addition appends to it."""
    text = original.strip()
    for section in sections:
        if section["action"] == ACTION_ADDS:
            text = PART_SEPARATOR.join(part for part in (text, section["text"]) if part)
        else:
            text = "" if section["action"] == ACTION_REMOVES else section["text"]
    return text


# CORE - AMENDMENTS ---------------------------------------------------------------- #


class TextAmendments:
    """The amendments of one wiring, by the name of the text and the part that each changes, with the parts that a text had."""

    def __init__(self, entries: Iterable[Entry]) -> None:
        self._by_target: Dict[str, Dict[str, List[Tuple[Entry, dict]]]] = {}
        self._applied: Set[Tuple[str, str]] = set()
        self._added_chars: Dict[str, int] = {}
        for entry in entries:
            for section in entry.fields["parts"]:
                self._by_target.setdefault(entry.fields["target"], {}).setdefault(section["part"], []).append((entry, section))

    @property
    def added_chars(self) -> Mapping[str, int]:
        """Give, read-only and by the name of each text whose parts were amended so far, how many characters the amendments made it longer, 0 for one that they made no longer."""
        return MappingProxyType(self._added_chars)

    def amend_text(self, text: str, facts, issues) -> str:
        """Apply the amendments of a text's name to the parts it marks, the markers staying, and report each part that it does not mark, once per amending module. A text with no marker is not judged: another text of its name, such as a skill's body beside its description, may have them."""
        parts = self._by_target.get(facts.name, {})
        marked = {part.name: text[part.text_start : part.text_end] for part in reversed(amendable_parts(text)[0])} if parts else {}
        if not marked:
            return text
        own_length = len(text)
        for part, amending in parts.items():
            if part in marked:
                self._applied.add((facts.name, part))
                text, _has_part = replace_amendable(text, part, final_text(marked[part], [section for _entry, section in amending]))
                continue
            for module in dict.fromkeys(entry.module for entry, _section in amending):
                issues.add(entry_source(issues.module_source(module), AMENDMENTS_TYPE, facts.name), f"amends the part {part}, which {facts.name} does not mark as amendable")
        # Set and never summed: the steps can see one text twice under one name.
        self._added_chars[facts.name] = max(0, len(text) - own_length)
        return text

    def unapplied(self) -> List[str]:
        """List each amendment that changed no text, since no text has its name or its part, with its file."""
        return [
            f"{entry.name}: the part {part} of {target}"
            for target, parts in self._by_target.items()
            for part, amending in parts.items()
            if (target, part) not in self._applied
            for entry, _section in amending
        ]
