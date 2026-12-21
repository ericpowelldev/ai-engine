"""The form of a handed procedure: a procedure that a module's connector hands, with an optional input, an optional group of keys per brand, and the optional entry name of the module that brought it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional

from lib.forms.handed import add_brought_by, brought_by_problem, is_text, name_problem, optional_text_problem
from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

PROCEDURE = "procedure"

STARTED_BY_AGENT = "agent"
STARTED_BY_BOTH = "both"
STARTED_BY_USER = "user"
STARTED_BY_VALUES = (STARTED_BY_AGENT, STARTED_BY_BOTH, STARTED_BY_USER)

BRAND_KEYS_FIELD = "brand_keys"
INPUT_FIELD = "input"

# HELPERS ---------------------------------------------------------------- #


def brand_keys_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the optional groups of keys per brand of a handed text, or None: an object whose keys are brands and whose values are objects."""
    groups = value.get(BRAND_KEYS_FIELD, {})
    if not isinstance(groups, dict):
        return f"the value's {BRAND_KEYS_FIELD} is not an object"
    for brand, keys in groups.items():
        if not is_valid_path_name(brand):
            return f"the value's {BRAND_KEYS_FIELD} has the key {brand!r}, which is no brand"
        if not isinstance(keys, dict):
            return f"the value's {BRAND_KEYS_FIELD} {brand} is not an object"
    return None


def input_and_brand_keys_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the optional input and groups of keys per brand of a handed text, or None."""
    return optional_text_problem(value, INPUT_FIELD) or brand_keys_problem(value)


def add_input_and_brand_keys(value: dict, input_hint: Optional[str], brand_keys: Optional[Mapping[str, Mapping[str, Any]]]) -> dict:
    """Give a handed value with its input and its groups of keys per brand, each left out when it is not given."""
    if input_hint is not None:
        value[INPUT_FIELD] = input_hint
    if brand_keys:
        value[BRAND_KEYS_FIELD] = {brand: dict(keys) for brand, keys in brand_keys.items()}
    return value


def procedure_fields_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the fields of a procedure besides its name, or None."""
    if not isinstance(value, dict):
        return "the value is not an object"
    if not is_text(value.get("description")):
        return "the value has no text description"
    if value.get("started_by") not in STARTED_BY_VALUES:
        return f"the value's started_by is not one of {', '.join(STARTED_BY_VALUES)}"
    if not isinstance(value.get("body"), str):
        return "the value's body is not a text"
    return input_and_brand_keys_problem(value)


# CORE - PROCEDURE FORM ---------------------------------------------------------------- #


def build_procedure(
    name: str,
    description: str,
    started_by: str,
    body: str,
    input_hint: Optional[str] = None,
    brand_keys: Optional[Mapping[str, Mapping[str, Any]]] = None,
    brought_by: Optional[str] = None,
) -> dict:
    """Build a handed procedure, leaving out an input, groups of keys, or a bringing module that are not given."""
    value = {"name": name, "description": description, "started_by": started_by, "body": body}
    add_input_and_brand_keys(value, input_hint, brand_keys)
    return add_brought_by(value, brought_by)


def procedure_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a handed procedure, or None."""
    return procedure_fields_problem(value) or name_problem(value, "name") or brought_by_problem(value)
