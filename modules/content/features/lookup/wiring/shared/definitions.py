"""Write connector of the feature `lookup`: writes, for each item in effect of the session, the definition of each module that brings an item of its content-type and name, in load order, with the one in effect last and marked, as the definitions file that the script `lookup` reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from lib.documents.item import SHARED_FIELD
from lib.files.files import render_json_object

from ...definitions_file import DEFINITIONS_FILE_NAME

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
    """Give the facts of each entry of routed content, by content-type, without the documents that it shares with other entries."""
    for content_type, entries in content.items():
        for entry in entries:
            yield content_type, entry.name, entry.module, {key: value for key, value in entry.fields.items() if key != SHARED_FIELD}


def skill_found(skills: Iterable) -> Iterable[Found]:
    """Give the facts of each skill, under its content-type."""
    for skill in skills:
        fields = {
            "description": skill.description,
            "body": skill.body,
            "triggered_by": skill.triggered_by,
            "input": skill.input,
            "filetypes": skill.filetypes,
            "brand_keys": skill.brand_keys,
        }
        yield skill.content_type, skill.name, skill.module, fields


def found_in_effect(texts) -> Dict[Tuple[str, str], Found]:
    """Give the facts in effect by content-type and name: the routed content, then each skill that no entry has, or that a module other than the entry's own brings in its place."""
    found = {(item[0], item[1]): item for item in content_found(texts.content)}
    for item in skill_found(texts.skills.values()):
        key = (item[0], item[1])
        if key not in found or found[key][2] != item[2]:
            found[key] = item
    return found


def found_replaced(texts) -> Iterable[Found]:
    """Give the facts of each item that a later module replaced: the skills, then the entries, so that of one module the entry is kept."""
    yield from skill_found(texts.replaced_skills)
    yield from content_found(texts.replaced_content)


def definition(item: Found, in_effect: bool, modules: Mapping[str, Any]) -> Dict[str, Any]:
    """Build one definition: its content-type, its name, the folder and the label of the module that brings it, whether it is in effect, and its fields."""
    content_type, name, module_key, fields = item
    module = modules[module_key]
    return {"content_type": content_type, "name": name, "module_folder": str(module.folder), "module_label": module.label, "in_effect": in_effect, "fields": plain(fields)}


def all_definitions(texts, modules: Sequence[Any]) -> List[Dict[str, Any]]:
    """List, for each item in effect, one definition per module that brings an item of its content-type and name: the replaced ones in load order, then the one in effect. Of a module that brought several, the last replaced is kept, and the module in effect has only the one in effect. A replaced item of a content-type and name with nothing in effect is left out."""
    by_key = {module.key: module for module in modules}
    position = {module.key: index for index, module in enumerate(modules)}
    in_effect = found_in_effect(texts)
    earlier: Dict[Tuple[str, str], Dict[str, Found]] = {key: {} for key in in_effect}
    for item in found_replaced(texts):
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
    definitions = all_definitions(context.texts, context.modules)
    context.writer.write(context.places.wired_module_file(context.module_key, DEFINITIONS_FILE_NAME), render_json_object({"definitions": definitions}))
