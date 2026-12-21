"""The form of a handed piece of content loaded on demand: its name, its content-type, its body, and an optional description, file patterns, input, groups of keys per brand, and folder of the module that brought it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from lib.documents.routing import filetypes_problem
from lib.forms.handed import add_module_folder, content_type_problem, is_text, module_folder_problem, name_problem
from lib.forms.procedure import add_input_and_brand_keys, input_and_brand_keys_problem

# CONSTANTS ---------------------------------------------------------------- #

ON_DEMAND_PIECE = "on_demand_piece"

# HELPERS ---------------------------------------------------------------- #


def _filetypes_problem(value: dict) -> Optional[str]:
    """Return what is wrong with the optional file patterns of a piece, or None."""
    problem = filetypes_problem(value.get("filetypes", []))
    return f"the value's {problem}" if problem else None


# CORE - ON-DEMAND PIECE FORM ---------------------------------------------------------------- #


def build_on_demand_piece(
    name: str,
    content_type: str,
    body: str,
    description: str = "",
    filetypes: Sequence[str] = (),
    input_hint: Optional[str] = None,
    brand_keys: Optional[Mapping[str, Mapping[str, Any]]] = None,
    module_folder: Optional[str] = None,
) -> dict:
    """Build a handed piece of content loaded on demand, leaving out an input, groups of keys, or a bringing module that are not given."""
    value = {"name": name, "content_type": content_type, "description": description, "body": body, "filetypes": list(filetypes)}
    add_input_and_brand_keys(value, input_hint, brand_keys)
    return add_module_folder(value, module_folder)


def on_demand_piece_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a handed piece of content loaded on demand, or None. The description may be empty or missing, the body may not."""
    if not isinstance(value, dict):
        return "the value is not an object"
    if not is_text(value.get("body")):
        return "the value has no text body"
    if not isinstance(value.get("description", ""), str):
        return "the value's description is not a text"
    return (
        name_problem(value, "name")
        or content_type_problem(value)
        or _filetypes_problem(value)
        or input_and_brand_keys_problem(value)
        or module_folder_problem(value)
    )
