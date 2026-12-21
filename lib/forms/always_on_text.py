"""The form of a handed piece of the always-on text: its text, its place, and an optional content-type and entry name of the module that brought it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Optional

from lib.forms.handed import add_brought_by, brought_by_problem, content_type_problem

# CONSTANTS ---------------------------------------------------------------- #

ALWAYS_ON_TEXT = "always_on_text"

# CORE - ALWAYS-ON TEXT FORM ---------------------------------------------------------------- #


def build_always_on_text(text: str, place: int, content_type: Optional[str] = None, brought_by: Optional[str] = None) -> dict:
    """Build a handed piece of the always-on text, leaving out a content-type or a bringing module that is not given."""
    value = {"text": text, "place": place}
    if content_type is not None:
        value["content_type"] = content_type
    return add_brought_by(value, brought_by)


def always_on_text_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a handed piece of the always-on text, or None. A place is a whole number, a lower place coming first."""
    if not isinstance(value, dict):
        return "the value is not an object"
    if not isinstance(value.get("text"), str):
        return "the value's text is not a text"
    place = value.get("place")
    if not isinstance(place, int) or isinstance(place, bool):
        return "the value's place is not a whole number"
    if "content_type" in value:
        problem = content_type_problem(value)
        if problem:
            return problem
    return brought_by_problem(value)
