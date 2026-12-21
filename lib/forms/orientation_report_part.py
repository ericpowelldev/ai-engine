"""The form of a part for the orientation report: a named text, or a named module script that is run at the start of a session with the folder the session started in."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, List, Optional, Sequence

from lib.forms.handed import text_fields_problem
from lib.runs.runs import run_words

# CONSTANTS ---------------------------------------------------------------- #

ORIENTATION_REPORT_PART = "orientation_report_part"
SCRIPT_PART_FIELDS = ("name", "module_folder", "script")
TEXT_PART_FIELDS = ("name",)

# HELPERS ---------------------------------------------------------------- #


def _arguments_problem(arguments: Any) -> Optional[str]:
    """Return what is wrong with the arguments of a script part, or None: a missing list is no arguments."""
    if arguments is None:
        return None
    if not isinstance(arguments, list) or not all(isinstance(argument, str) for argument in arguments):
        return "the value's arguments are not a list of texts"
    return None


# CORE - ORIENTATION REPORT PARTS ---------------------------------------------------------------- #


def build_text_part(name: str, text: str) -> dict:
    """Build a part for the orientation report that is a text."""
    return {"name": name, "text": text}


def build_script_part(name: str, module_folder: str, script: str, arguments: Sequence[str] = ()) -> dict:
    """Build a part for the orientation report that names a script of the module in a folder, with its arguments."""
    return {"name": name, "module_folder": str(module_folder), "script": script, "arguments": list(arguments)}


def is_script_part(part: dict) -> bool:
    """Tell whether a part names a script in place of a text."""
    return "script" in part


def orientation_report_part_problem(value: Any) -> Optional[str]:
    """Return what is wrong with a part for the orientation report, or None. A part has a text or a script, never both."""
    problem = text_fields_problem(value, TEXT_PART_FIELDS)
    if problem:
        return problem
    if "text" in value and "script" in value:
        return "the value has both a text and a script"
    if is_script_part(value):
        return text_fields_problem(value, SCRIPT_PART_FIELDS) or _arguments_problem(value.get("arguments"))
    return None if isinstance(value.get("text"), str) else "the value has neither a text nor a script"


def script_part_words(engine_root, wired_folder, part: dict) -> List[str]:
    """Give the words that run a script part of a wired folder through the engine's entry script with no shell. The part runs in the folder the session started in, which it reads as its working folder."""
    return run_words(engine_root, wired_folder, part["module_folder"], part["script"], list(part.get("arguments") or ()))
