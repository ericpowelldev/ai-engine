"""Reading every value handed under the name of a form, and the checks of fields that the forms share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import Any, Callable, List, Optional, Sequence, Tuple

from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

# A character that a name of a handed item never holds, since the name may build a path or be named in a text.
NAME_UNSAFE_CHARACTER = re.compile(r"[\s{}/\\]")

# The optional field of a handed text that names the entry of the module that brought the text, when another module hands it.
BROUGHT_BY_FIELD = "brought_by"

# HELPERS ---------------------------------------------------------------- #


def is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def name_problem(value: Any, key: str) -> Optional[str]:
    """Return what is wrong when a field of an object is no name: a text with no space, brace, or slash, that does not start with a dot."""
    name = value.get(key)
    if not is_text(name):
        return f"the value has no text {key}"
    if NAME_UNSAFE_CHARACTER.search(name) or name.startswith("."):
        return f"the value's {key} {name!r} holds a space, a brace, or a slash, or starts with a dot"
    return None


def content_type_problem(value: Any, key: str = "content_type") -> Optional[str]:
    """Return what is wrong when a field of an object is no content-type's name: lowercase letters and digits joined by single hyphens."""
    if not is_valid_path_name(value.get(key)):
        return f"the value's {key} is not lowercase letters and digits joined by single hyphens"
    return None


def optional_text_problem(value: Any, key: str) -> Optional[str]:
    """Return what is wrong when an optional field of an object is present and is no text with something in it, or None."""
    if key in value and not is_text(value[key]):
        return f"the value's {key} is not a text with something in it"
    return None


def brought_by_problem(value: Any) -> Optional[str]:
    """Return what is wrong when the optional field `brought_by` of an object is present and is no text with something in it, or None. Whether it names a loaded module is for the baseline to say."""
    return optional_text_problem(value, BROUGHT_BY_FIELD)


def add_brought_by(value: dict, brought_by: Optional[str]) -> dict:
    """Give a handed value with the module that brought its text, when it is given."""
    if brought_by is not None:
        value[BROUGHT_BY_FIELD] = brought_by
    return value


def text_fields_problem(value: Any, keys: Sequence[str]) -> Optional[str]:
    """Return what is wrong when a value is not an object holding each key as a text with something in it, or None."""
    if not isinstance(value, dict):
        return "the value is not an object"
    for key in keys:
        if not is_text(value.get(key)):
            return f"the value has no text {key}"
    return None


# CORE - HANDED VALUES ---------------------------------------------------------------- #


def handed_forms(handoffs, name: str, problem_of: Callable[[Any], Optional[str]]) -> Tuple[List[dict], List[str]]:
    """Give the values handed under a form's name that are in its form, in the order handed, and one problem for each value that is not. `handoffs` is anything with `get(name)` that lists the values handed."""
    values: List[dict] = []
    problems: List[str] = []
    for value in handoffs.get(name) or ():
        problem = problem_of(value)
        if problem is None:
            values.append(value)
        else:
            problems.append(f"the handoff {name}: {problem}")
    return values, problems
