"""Reading every value handed under the name of a form, and the checks of fields that the forms share."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
from typing import Any, Callable, List, Mapping, Optional, Sequence, Tuple

from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

# The form of the name of a handed skill: letters, digits, hyphens, and underscores, which every file system takes as a folder or a file name.
NAME_FORM = re.compile(r"[A-Za-z0-9_-]+")

# The optional field of a handed text that gives the absolute folder of the module that brought the text, when another module hands it.
MODULE_FOLDER_FIELD = "module_folder"

# The optional field of a handed skill that gives the absolute folder of the item it comes from.
FOLDER_FIELD = "folder"

# HELPERS ---------------------------------------------------------------- #


def is_text(value: Any) -> bool:
    """Tell whether a value is a text with something in it."""
    return isinstance(value, str) and bool(value.strip())


def text_of(fields: Mapping[str, Any], key: str) -> str:
    """Give a text field of a mapping, or an empty text when it is missing or not text."""
    value = fields.get(key)
    return value if isinstance(value, str) else ""


def name_problem(value: Any, key: str) -> Optional[str]:
    """Return what is wrong when a field of an object is no name: a text in the form `NAME_FORM`."""
    name = value.get(key)
    if not is_text(name):
        return f"the value has no text {key}"
    if not NAME_FORM.fullmatch(name):
        return f"the value's {key} {name!r} holds a character other than letters, digits, hyphens, and underscores"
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


def folder_problem(value: Any, key: str) -> Optional[str]:
    """Return what is wrong when an optional field of an object is present and is no absolute path, or None. Whether a module's folder is a loaded one is for the baseline to say."""
    problem = optional_text_problem(value, key)
    if problem is None and key in value:
        if "\0" in value[key]:
            return f"the value's {key} holds a NUL character"
        if not os.path.isabs(value[key]):
            return f"the value's {key} is not an absolute path"
    return problem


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
