"""The content step of the stage that removes markers: keeps or drops each `when` stretch by the resolved settings of the text's own module, then removes the `amendable` markers and keeps their text. A marker inside a code fence is literal text, and a text with a broken marker stays as written, with a wiring issue."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.documents.markers import WHEN, read_markers, remove_amendable, resolve_when

# CONSTANTS ---------------------------------------------------------------- #

MARKER_OPENING = "<!--"

# HELPERS ---------------------------------------------------------------- #


def module_settings(facts, issues) -> dict:
    """Give the resolved settings of the text's own module, reporting a module that is not loaded."""
    settings = facts.context.settings_of(facts.module)
    if settings is None:
        issues.add(facts.source, f"the when markers cannot be resolved: module {facts.module} is not loaded")
        return {}
    return settings


# CORE - MARKERS ---------------------------------------------------------------- #


def remove_markers(text: str, facts, issues) -> str:
    """Resolve the `when` stretches of a text and remove its `amendable` markers, reporting each problem."""
    if MARKER_OPENING not in text:
        return text
    markers, problem = read_markers(text)
    if problem:
        issues.add(facts.source, problem)
        return text
    if any(marker.kind == WHEN for marker in markers):
        text, problems = resolve_when(text, module_settings(facts, issues))
        for found in problems:
            issues.add(facts.source, found)
    text, problems = remove_amendable(text)
    for found in problems:
        issues.add(facts.source, found)
    return text
