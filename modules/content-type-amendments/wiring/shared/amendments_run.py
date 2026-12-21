"""The amendments of one wiring run: the hand connector gathers them by target and part, the content step of the amend stage applies them to each text whose name is a target, and the read connector reports each target that no text has and each part that a target does not mark."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import weakref
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set, Tuple

from baseline.content.entry import Entry, entry_source

from .amended_parts import amend_parts

# TYPES ---------------------------------------------------------------- #

# The actions on each part of each target, in load order: target, then part, then a list of `{"action", "text", "module"}`.
TargetParts = Dict[str, Dict[str, List[dict]]]


@dataclass
class RunAmendments:
    """The amendments of one run, the targets that a text of the run has, and the parts that those texts mark, as (target, part)."""

    by_target: TargetParts
    seen_targets: Set[str] = field(default_factory=set)
    marked_parts: Set[Tuple[str, str]] = field(default_factory=set)


# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPE = "amendments"

# VARIABLES ---------------------------------------------------------------- #

# The amendments of each run, by the run's issues, which the connectors and the content steps of one run share: the read connector reports what the content step saw of the run's texts.
runs: "weakref.WeakKeyDictionary[Any, RunAmendments]" = weakref.WeakKeyDictionary()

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


# CORE - HAND CONNECTOR ---------------------------------------------------------------- #


def prepare_amendments(context) -> None:
    """Gather the routed amendments of the run for the content step."""
    runs[context.issues] = RunAmendments(target_parts(list(context.content.get(CONTENT_TYPE, ()))))


# CORE - CONTENT STEP ---------------------------------------------------------------- #


def amend_text(text: str, facts, issues) -> str:
    """Content step of the amend stage: apply the amendments whose target is the text's name to the parts the text marks, the markers staying."""
    run = runs.get(issues)
    parts = run.by_target.get(facts.name) if run is not None else None
    if not parts:
        return text
    run.seen_targets.add(facts.name)
    amended, marked = amend_parts(text, parts)
    run.marked_parts.update((facts.name, part) for part in marked)
    return amended


# CORE - READ CONNECTOR ---------------------------------------------------------------- #


def report_amendments(context) -> None:
    """Warn about each amended text that is absent from the run, and each amended part that its text does not mark, once per amending module."""
    run = runs.pop(context.issues, None)
    if run is None:
        return
    for target, parts in run.by_target.items():
        for part, actions in parts.items():
            for module in amending_modules(actions):
                source = entry_source(module, CONTENT_TYPE, target)
                if target not in run.seen_targets:
                    context.issues.add(source, f"amends the part {part} of {target}, and no loaded module brings a text named {target}")
                elif (target, part) not in run.marked_parts:
                    context.issues.add(source, f"amends the part {part}, which {target} does not mark as amendable")
