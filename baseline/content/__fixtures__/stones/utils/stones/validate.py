"""Validator of the invented content-type `stones`: one JSON file per item, each holding a list of stones."""

# IMPORTS ---------------------------------------------------------------- #

import json
from pathlib import Path

# CORE - STONE VALIDATOR ---------------------------------------------------------------- #


def validate(path, limits):
    """Return the entries of one item and a list of problems."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [], [f"cannot read: {error}"]
    if not isinstance(data, dict) or not isinstance(data.get("stones"), list):
        return [], ["missing stones"]
    entries = []
    problems = []
    for stone in data["stones"]:
        if not isinstance(stone, dict) or not isinstance(stone.get("name"), str):
            problems.append("a stone has no name")
            continue
        maximum = limits.get("max_text")
        if maximum is not None and len(stone.get("body", "")) > maximum:
            problems.append(f"{stone['name']}: body is over the limit")
            continue
        entries.append({"name": stone["name"], "fields": dict(stone)})
    return entries, problems
