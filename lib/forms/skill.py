"""The form of a handed skill: a text that an agent loads by its name, with who starts it, and what its wiring and its placeholders need to know of where it comes from."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from lib.documents.routing import FILETYPES_KEY, filetypes_problem
from lib.forms.handed import FOLDER_FIELD, MODULE_FOLDER_FIELD, content_type_problem, folder_problem, is_text, name_problem, optional_text_problem
from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

SKILL = "skill"

# Who starts a skill: anyone, the agent alone, the architect alone, or only another skill that opens it.
TRIGGERED_BY_FIELD = "triggered_by"
TRIGGERED_BY_ANY = "any"
TRIGGERED_BY_AGENT = "agent"
TRIGGERED_BY_ARCHITECT = "architect"
TRIGGERED_BY_SKILLS = "skills"
TRIGGERED_BY_VALUES = (TRIGGERED_BY_ANY, TRIGGERED_BY_AGENT, TRIGGERED_BY_ARCHITECT, TRIGGERED_BY_SKILLS)

BRAND_KEYS_FIELD = "brand_keys"
CONTENT_TYPE_FIELD = "content_type"
INPUT_FIELD = "input"
# The word that the skill's content-type chose for the kind of its body, such as the part that the body has in an item.
KIND_FIELD = "kind"
# The name that the content steps know the skill's texts by, when it differs from the skill's name.
TEXT_NAME_FIELD = "text_name"

# The content-type of a skill that states none.
DEFAULT_CONTENT_TYPE = "skills"

# HELPERS ---------------------------------------------------------------- #


def triggered_by_problem(fields: Mapping[str, Any]) -> Optional[str]:
    """Return what is wrong with who starts a skill, or None. A missing value means anyone."""
    if fields.get(TRIGGERED_BY_FIELD, TRIGGERED_BY_ANY) not in TRIGGERED_BY_VALUES:
        return f"{TRIGGERED_BY_FIELD} must be one of {', '.join(TRIGGERED_BY_VALUES)}"
    return None


def _brand_keys_problem(value: Mapping[str, Any]) -> Optional[str]:
    """Return what is wrong with the groups of keys per brand of a skill, or None: an object whose keys are brands and whose values are objects."""
    groups = value.get(BRAND_KEYS_FIELD, {})
    if not isinstance(groups, dict):
        return f"the value's {BRAND_KEYS_FIELD} is not an object"
    for brand, keys in groups.items():
        if not is_valid_path_name(brand):
            return f"the value's {BRAND_KEYS_FIELD} has the key {brand!r}, which is no brand"
        if not isinstance(keys, dict):
            return f"the value's {BRAND_KEYS_FIELD} {brand} is not an object"
    return None


# CORE - SKILL FORM ---------------------------------------------------------------- #


def build_skill(
    name: str,
    description: str,
    body: str,
    *,
    triggered_by: str = TRIGGERED_BY_ANY,
    input_hint: Optional[str] = None,
    filetypes: Sequence[str] = (),
    brand_keys: Optional[Mapping[str, Mapping[str, Any]]] = None,
    text_name: Optional[str] = None,
    content_type: str = DEFAULT_CONTENT_TYPE,
    module_folder: Optional[str] = None,
    folder: Optional[str] = None,
    kind: Optional[str] = None,
) -> dict:
    """Build a handed skill, leaving out each field that is not given or empty."""
    value = {"name": name, "description": description, "body": body, TRIGGERED_BY_FIELD: triggered_by, CONTENT_TYPE_FIELD: content_type}
    optional = {
        INPUT_FIELD: input_hint,
        FILETYPES_KEY: list(filetypes),
        BRAND_KEYS_FIELD: {brand: dict(keys) for brand, keys in (brand_keys or {}).items()},
        TEXT_NAME_FIELD: text_name,
        MODULE_FOLDER_FIELD: module_folder,
        FOLDER_FIELD: folder,
        KIND_FIELD: kind,
    }
    value.update({key: item for key, item in optional.items() if item})
    return value


def skill_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a handed skill, or None."""
    if not isinstance(value, dict):
        return "the value is not an object"
    if not is_text(value.get("description")):
        return "the value has no text description"
    if not isinstance(value.get("body"), str):
        return "the value's body is not a text"
    return (
        name_problem(value, "name")
        or triggered_by_problem(value)
        or (content_type_problem(value) if CONTENT_TYPE_FIELD in value else None)
        or filetypes_problem(value.get(FILETYPES_KEY, []))
        or optional_text_problem(value, INPUT_FIELD)
        or optional_text_problem(value, KIND_FIELD)
        or optional_text_problem(value, TEXT_NAME_FIELD)
        or _brand_keys_problem(value)
        or folder_problem(value, MODULE_FOLDER_FIELD)
        or folder_problem(value, FOLDER_FIELD)
    )
