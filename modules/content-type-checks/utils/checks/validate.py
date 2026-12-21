"""Validator of the content-type `checks`: reads one check folder and returns its entry."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, List, Optional, Tuple

from lib.forms.handed import is_text

# CONSTANTS ---------------------------------------------------------------- #

BRACES = "{}"
CURRENT_FOLDER_PREFIX = "./"
DECLARATION_FILE = "check.json"
NAME_FORM = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
ON_FINDING_VALUES = ("blocks", "warns")
OPTIONAL_FIELDS = ("enabled", "filetypes", "rule", "wiring")
REQUIRED_TEXT_FIELDS = ("when", "on_finding", "script")
WIRING_LISTS = ("agent_brands", "platforms")

# HELPERS ---------------------------------------------------------------- #


def _read_declaration(folder: Path) -> Tuple[Any, Optional[str]]:
    """Read the declaration of a check folder, giving it or a problem."""
    try:
        return json.loads((folder / DECLARATION_FILE).read_text(encoding="utf-8")), None
    except (OSError, ValueError) as error:
        return None, f"cannot read {DECLARATION_FILE}: {error}"


def _name_problem(declaration: dict, folder: Path) -> Optional[str]:
    """Return what is wrong with the name of a check, or None."""
    name = declaration.get("name")
    if not is_text(name):
        return "name is missing"
    if not NAME_FORM.fullmatch(name):
        return "name must be lower case letters and digits, joined by hyphens"
    if name != folder.name:
        return f"name {name} differs from the name of its folder"
    return None


def _script_problem(folder: Path, script: str) -> Optional[str]:
    """Return what is wrong with the path of a check's script, or None: it names a file inside the check's folder."""
    target = (folder / script).resolve()
    if not target.is_relative_to(folder.resolve()):
        return "script must be a file inside the folder of the check"
    if not target.is_file():
        return f"script {script} is not a file of the check's folder"
    return None


def _wiring_problem(wiring: Any) -> Optional[str]:
    """Return what is wrong with the form of a `wiring` group, or None. Whether its items are known is for the baseline to say."""
    if not isinstance(wiring, dict):
        return "wiring must be an object"
    for key in WIRING_LISTS:
        if key in wiring and (not isinstance(wiring[key], list) or not all(isinstance(item, str) for item in wiring[key])):
            return f"wiring {key} must be a list of text"
    return None


def _filetype_problem(pattern: str) -> Optional[str]:
    """Return what is wrong with one file pattern, or None: a pattern that can never match."""
    if any(character in pattern for character in BRACES):
        return f"filetypes pattern {pattern} holds a brace, which no pattern reads: list each alternative as a pattern of its own"
    if pattern.startswith(CURRENT_FOLDER_PREFIX):
        return f"filetypes pattern {pattern} starts with {CURRENT_FOLDER_PREFIX}: write it relative to the project folder, without {CURRENT_FOLDER_PREFIX}"
    return None


def _optional_problem(declaration: dict) -> Optional[str]:
    """Return what is wrong with an optional field of a declaration, or None."""
    filetypes = declaration.get("filetypes", [])
    if not isinstance(filetypes, list) or not all(is_text(item) for item in filetypes):
        return "filetypes must be a list of text"
    for pattern in filetypes:
        problem = _filetype_problem(pattern)
        if problem:
            return problem
    if "rule" in declaration and not is_text(declaration["rule"]):
        return "rule must be a text with something in it"
    if "enabled" in declaration and not isinstance(declaration["enabled"], bool):
        return "enabled must be true or false"
    if "wiring" in declaration:
        return _wiring_problem(declaration["wiring"])
    return None


def _declaration_problem(declaration: Any, folder: Path) -> Optional[str]:
    """Return the first thing wrong with a declaration, or None."""
    if not isinstance(declaration, dict):
        return f"{DECLARATION_FILE} must hold an object"
    problem = _name_problem(declaration, folder)
    if problem:
        return problem
    for field in REQUIRED_TEXT_FIELDS:
        if not is_text(declaration.get(field)):
            return f"{field} is missing"
    if declaration["on_finding"] not in ON_FINDING_VALUES:
        return f"on_finding must be one of {', '.join(ON_FINDING_VALUES)}"
    return _script_problem(folder, declaration["script"]) or _optional_problem(declaration)


def _entry_fields(declaration: dict, folder: Path) -> dict:
    """Build the fields of the entry: the fields of the declaration that are given, with the script as an absolute path."""
    fields = {field: declaration[field] for field in REQUIRED_TEXT_FIELDS}
    fields["script"] = str((folder / declaration["script"]).resolve())
    for field in OPTIONAL_FIELDS:
        if field in declaration:
            fields[field] = declaration[field]
    return fields


# CORE - CHECK VALIDATION ---------------------------------------------------------------- #


def validate(path, limits) -> Tuple[List[dict], List[str]]:
    """Return the entry of one check folder and the problems found: a check with a problem gives no entry."""
    folder = Path(path)
    if not folder.is_dir():
        return [], ["a check is a folder"]
    declaration, problem = _read_declaration(folder)
    problem = problem or _declaration_problem(declaration, folder)
    if problem:
        return [], [problem]
    return [{"name": declaration["name"], "fields": _entry_fields(declaration, folder)}], []
