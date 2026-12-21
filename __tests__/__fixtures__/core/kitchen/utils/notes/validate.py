"""Validator of the content-type `notes` of the fixture module: one JSON file per note."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path

# CORE - NOTE VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the one note of an item and a list of problems."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [], [f"cannot read: {error}"]
    if not isinstance(data, dict) or not isinstance(data.get("name"), str):
        return [], ["a note has no name"]
    return [{"name": data["name"], "fields": data}], []
