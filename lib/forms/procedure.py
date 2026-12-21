"""The form of a handed procedure: a procedure that a module's connector hands, with an optional input, an optional group of keys per brand, an optional name of its texts for the content steps, and the optional folder of the module that brought it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional

from lib.forms.handed import add_module_folder, is_text, module_folder_problem, name_problem, optional_text_problem
from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

PROCEDURE = "procedure"

STARTED_BY_FIELD = "started_by"
# The one value of `started_by`: only the architect starts the procedure. Without the key, the agent or the architect starts it.
STARTED_BY_ARCHITECT = "architect"
STARTED_BY_VALUES = (STARTED_BY_ARCHITECT,)

BRAND_KEYS_FIELD = "brand_keys"
INPUT_FIELD = "input"
# The optional field that names a procedure's description and body for the content steps, when that name differs from the procedure's name.
TEXT_NAME_FIELD = "text_name"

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
    if STARTED_BY_FIELD in value and value[STARTED_BY_FIELD] not in STARTED_BY_VALUES:
        return f"the value's {STARTED_BY_FIELD} is not {', '.join(STARTED_BY_VALUES)}"
    if not isinstance(value.get("body"), str):
        return "the value's body is not a text"
    return input_and_brand_keys_problem(value) or optional_text_problem(value, TEXT_NAME_FIELD)


# CORE - PROCEDURE FORM ---------------------------------------------------------------- #


def build_procedure(
    name: str,
    description: str,
    started_by: Optional[str],
    body: str,
    input_hint: Optional[str] = None,
    brand_keys: Optional[Mapping[str, Mapping[str, Any]]] = None,
    module_folder: Optional[str] = None,
    text_name: Optional[str] = None,
) -> dict:
    """Build a handed procedure, leaving out who starts it (anyone), an input, groups of keys, a bringing module's folder, or a text name that are not given."""
    value = {"name": name, "description": description, "body": body}
    if started_by is not None:
        value[STARTED_BY_FIELD] = started_by
    add_input_and_brand_keys(value, input_hint, brand_keys)
    if text_name is not None:
        value[TEXT_NAME_FIELD] = text_name
    return add_module_folder(value, module_folder)


def procedure_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a handed procedure, or None."""
    return procedure_fields_problem(value) or name_problem(value, "name") or module_folder_problem(value)
