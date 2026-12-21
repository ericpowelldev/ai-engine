"""Write connector of content-lookup: writes, for each item in effect of the contributions, the definition of each module that brings an item of its content-type and name, in load order, with the one in effect last and marked, as the definitions file that the script `lookup` reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from baseline.contributions.collect import PROCEDURES_TEXT_TYPE
from lib.files.files import render_json_object
from lib.files.python_file import load_python_file

definitions_file = load_python_file(Path(__file__).resolve().parents[2] / "utils" / "lookup" / "definitions_file.py", once=True)

# HELPERS ---------------------------------------------------------------- #


def plain(value: Any) -> Any:
    """Give a value as plain data that JSON writes: every mapping an object, every list or tuple a list."""
    if isinstance(value, Mapping):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    return value


# The facts of one definition before it is written: its content-type, its name, the key of the module that brings it, and its fields.
Found = Tuple[str, str, str, Mapping]


def content_found(content: Mapping) -> Iterable[Found]:
    """Give the facts of each entry of routed content, by content-type."""
    for content_type, entries in content.items():
        for entry in entries:
            yield content_type, entry.name, entry.module, entry.fields


def procedure_found(procedures: Iterable) -> Iterable[Found]:
    """Give the facts of each procedure, under the content-type of procedures."""
    for procedure in procedures:
        fields = {"description": procedure.description, "body": procedure.body, "input": procedure.input, "brand_keys": procedure.brand_keys}
        if procedure.started_by is not None:
            fields["started_by"] = procedure.started_by
        yield PROCEDURES_TEXT_TYPE, procedure.name, procedure.module, fields


def on_demand_found(pieces: Iterable) -> Iterable[Found]:
    """Give the facts of each piece loaded on demand."""
    for piece in pieces:
        yield piece.content_type, piece.name, piece.module, {"description": piece.description, "body": piece.body, "filetypes": piece.filetypes}


def found_in_effect(contributions) -> Dict[Tuple[str, str], Found]:
    """Give the facts in effect by content-type and name: the routed content, the procedures, then each piece loaded on demand that no entry has, or that a module other than the entry's own brings in its place."""
    found = {(item[0], item[1]): item for item in content_found(contributions.content)}
    found.update(((item[0], item[1]), item) for item in procedure_found(contributions.procedures.values()))
    for item in on_demand_found(contributions.on_demand):
        key = (item[0], item[1])
        if key not in found or found[key][2] != item[2]:
            found[key] = item
    return found


def found_replaced(contributions) -> Iterable[Found]:
    """Give the facts of each item that a later module replaced: of the routed content, the procedures, and the pieces loaded on demand."""
    yield from content_found(contributions.replaced_content)
    yield from procedure_found(contributions.replaced_procedures)
    yield from on_demand_found(contributions.replaced_on_demand)


def definition(item: Found, in_effect: bool, modules: Mapping[str, Any]) -> Dict[str, Any]:
    """Build one definition: its content-type, its name, the folder and the label of the module that brings it, whether it is in effect, and its fields."""
    content_type, name, module_key, fields = item
    module = modules[module_key]
    return {"content_type": content_type, "name": name, "module_folder": str(module.folder), "module_label": module.label, "in_effect": in_effect, "fields": plain(fields)}


def all_definitions(contributions, modules: Sequence[Any]) -> List[Dict[str, Any]]:
    """List, for each item in effect, one definition per module that brings an item of its content-type and name: the replaced ones in load order, then the one in effect. Of a module that brought several, the last replaced is kept, and the module in effect has only the one in effect. A replaced item of a content-type and name with nothing in effect is left out."""
    by_key = {module.key: module for module in modules}
    position = {module.key: index for index, module in enumerate(modules)}
    in_effect = found_in_effect(contributions)
    earlier: Dict[Tuple[str, str], Dict[str, Found]] = {key: {} for key in in_effect}
    for item in found_replaced(contributions):
        key = (item[0], item[1])
        if key in earlier and item[2] != in_effect[key][2]:
            earlier[key][item[2]] = item
    definitions: List[Dict[str, Any]] = []
    for key, item in in_effect.items():
        for module_key in sorted(earlier[key], key=position.__getitem__):
            definitions.append(definition(earlier[key][module_key], False, by_key))
        definitions.append(definition(item, True, by_key))
    return definitions


# CORE - DEFINITIONS ---------------------------------------------------------------- #


def write_definitions(context) -> None:
    """Write the definitions file of the module in the wired folder."""
    definitions = all_definitions(context.contributions, context.modules)
    context.writer.write(definitions_file.definitions_path(context.module_key), render_json_object({"definitions": definitions}))
