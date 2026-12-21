"""The content step of the amend stage: it applies the amendments of the routed content whose target is the text's name to the parts the text marks, and reports each amended part that a marked text does not mark. An amendment whose target no text has is passed over silently."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List

from baseline.content.entry import Entry, entry_source
from lib.documents.markers import amendable_parts

from .amended_parts import amend_parts

# TYPES ---------------------------------------------------------------- #

# The actions on each part of each target, in load order: target, then part, then a list of `{"action", "text", "module"}`.
TargetParts = Dict[str, Dict[str, List[dict]]]

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "amendments"

# HELPERS ---------------------------------------------------------------- #


def target_parts(entries: List[Entry]) -> TargetParts:
    """Group the sections of the amendments by target and part in load order."""
    by_target: TargetParts = {}
    for entry in entries:
        target = entry.fields["target"]
        for section in entry.fields["parts"]:
            action = {"action": section["action"], "text": section["text"], "module": entry.module}
            by_target.setdefault(target, {}).setdefault(section["part"], []).append(action)
    return by_target


def amending_modules(actions: List[dict]) -> List[str]:
    """List the modules of a part's actions, each once, in load order."""
    return list(dict.fromkeys(action["module"] for action in actions))


def report_unmarked_parts(text: str, facts, issues, parts: Dict[str, List[dict]]) -> None:
    """Add an issue for each amended part that the text does not mark, once per amending module. A text with no marker at all is not judged: a target's other texts, such as a description beside a body, may carry the markers."""
    marked = {part.name for part in amendable_parts(text)[0]}
    if not marked:
        return
    for part, actions in parts.items():
        if part in marked:
            continue
        for module in amending_modules(actions):
            source = entry_source(issues.module_source(module), CONTENT_TYPE, facts.name)
            issues.add(source, f"amends the part {part}, which {facts.name} does not mark as amendable")


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def amend_text(text: str, facts, issues) -> str:
    """Content step of the amend stage: apply the amendments whose target is the text's name to the parts the text marks, the markers staying, and report each amended part that the text does not mark."""
    parts = target_parts(list(facts.context.content.get(CONTENT_TYPE, ()))).get(facts.name)
    if not parts:
        return text
    amended, _marked = amend_parts(text, parts)
    report_unmarked_parts(text, facts, issues, parts)
    return amended
