"""What the engine's file of names states: the names of its files and folders, and its keys."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, Set

from baseline.file_names import BASELINE_FOLDER_NAME

from .python_code import HOLE, parse_python, text_of

# CONSTANTS ---------------------------------------------------------------- #

NAMES_FILE_LABEL = f"{BASELINE_FOLDER_NAME}/file_names.py"

# The end of the name of a constant that holds the name of a file or a folder, or a path.
PLACE_CONSTANT = re.compile(r"(?:^|_)(?:FILE|FOLDER|PATH)(?:_NAME)?$")
KEY_CONSTANT = re.compile(r"_KEY$")

# The keys that objects of many kinds have, so that a text of one says nothing about a profile.
COMMON_KEYS = frozenset({"description", "envs", "name"})

# HELPERS ---------------------------------------------------------------- #


def stated_values(names_file: Path, constant: "re.Pattern[str]") -> Set[str]:
    """Read the texts that a file assigns at its top level to the constants whose names a pattern finds."""
    known: Dict[str, str] = {}
    for node in parse_python(names_file).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            known[node.targets[0].id] = text_of(node.value, known)
    return {value for name, value in known.items() if value and HOLE not in value and constant.search(name)}


def file_name_values(names_file: Path) -> Set[str]:
    """Read the names and paths that a file assigns at its top level to constants named for a file, a folder, or a path."""
    return stated_values(names_file, PLACE_CONSTANT)


def key_values(names_file: Path) -> Set[str]:
    """Read the keys that a file assigns at its top level to constants named for a key, without those that objects of many kinds have."""
    return stated_values(names_file, KEY_CONSTANT) - COMMON_KEYS
