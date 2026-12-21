"""Write connector of content-lookup: writes the definitions in effect, taken from the contributions, as the definitions file that the script `lookup` reads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

from baseline.contributions.collect import PROCEDURES_TEXT_TYPE
from lib.files.files import render_json_object
from lib.files.python_file import load_python_file

# CONSTANTS ---------------------------------------------------------------- #

DEFINITIONS_FILE_MODULE = Path(__file__).resolve().parents[2] / "utils" / "lookup" / "definitions_file.py"

# HELPERS ---------------------------------------------------------------- #


def _definitions_file_path(entry_name: str) -> str:
    """Read the path of the definitions file of the module's entry from the module's script folder, which owns it."""
    return load_python_file(DEFINITIONS_FILE_MODULE, "content_lookup_definitions_file").definitions_path(entry_name)


def plain(value: Any) -> Any:
    """Give a value as plain data that JSON writes: every mapping an object, every list or tuple a list."""
    if isinstance(value, Mapping):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    return value


def definition(content_type: str, name: str, module: str, fields: Mapping) -> Dict[str, Any]:
    """Build one definition: its content-type, its name, the module that brings it, and its fields."""
    return {"content_type": content_type, "name": name, "module": module, "fields": plain(fields)}


def content_definitions(content: Mapping) -> Iterable[Tuple[Tuple[str, str], Dict[str, Any]]]:
    """Give a definition for each entry of the routed content, by content-type and name."""
    for content_type, entries in content.items():
        for entry in entries:
            yield (content_type, entry.name), definition(content_type, entry.name, entry.module, entry.fields)


def procedure_definitions(procedures: Mapping) -> Iterable[Tuple[Tuple[str, str], Dict[str, Any]]]:
    """Give a definition for each procedure, under the content-type of procedures."""
    for name, procedure in procedures.items():
        fields = {"description": procedure.description, "started_by": procedure.started_by, "body": procedure.body, "input": procedure.input, "brand_keys": procedure.brand_keys}
        yield (PROCEDURES_TEXT_TYPE, name), definition(PROCEDURES_TEXT_TYPE, name, procedure.module, fields)


def on_demand_definitions(pieces: Iterable) -> Iterable[Tuple[Tuple[str, str], Dict[str, Any]]]:
    """Give a definition for each piece loaded on demand."""
    for piece in pieces:
        fields = {"description": piece.description, "body": piece.body, "filetypes": piece.filetypes}
        yield (piece.content_type, piece.name), definition(piece.content_type, piece.name, piece.module, fields)


def definitions_in_effect(contributions) -> List[Dict[str, Any]]:
    """List the definitions in effect: the routed content, the procedures, then each piece loaded on demand that a module other than the entry's own brings in its place, or that no entry has."""
    found: Dict[Tuple[str, str], Dict[str, Any]] = dict(content_definitions(contributions.content))
    found.update(procedure_definitions(contributions.procedures))
    for key, item in on_demand_definitions(contributions.on_demand):
        if key not in found or found[key]["module"] != item["module"]:
            found[key] = item
    return list(found.values())


# CORE - DEFINITIONS ---------------------------------------------------------------- #


def write_definitions(context) -> None:
    """Write the definitions file of the module's entry in the wired folder."""
    definitions = definitions_in_effect(context.contributions)
    context.writer.write(_definitions_file_path(context.module), render_json_object({"definitions": definitions}))
