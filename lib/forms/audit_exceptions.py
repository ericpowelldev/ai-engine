"""The form of the exceptions of an audit: the file `audit/exceptions.json` of a module or of an engine's root, a list of the findings that are right to leave, each with its reason."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, List, Mapping, Optional, Tuple

from lib.forms.audit_folder import AUDIT_FOLDER, entries_in_form, read_audit_file
from lib.forms.handed import text_fields_problem
from lib.names.names import stays_inside

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_EXCEPTIONS_FILE = AUDIT_FOLDER / "exceptions.json"
EXCEPTION_NAME = "exception"
AUDIT_FIELD = "audit"
PATH_FIELD = "path"
TEXT_FIELD = "text"
REASON_FIELD = "reason"
EXCEPTION_FIELDS = (AUDIT_FIELD, PATH_FIELD, TEXT_FIELD, REASON_FIELD)

# The line of a file that a message names, as in `notes/plan.md:12`.
LINE_IN_MESSAGE = re.compile(r"(\.[A-Za-z]\w*):\d+\b")

# HELPERS ---------------------------------------------------------------- #


def without_lines(message: str) -> str:
    """Give a message without the line number after each file that it names."""
    return LINE_IN_MESSAGE.sub(r"\1", message)


# CORE - EXCEPTIONS ---------------------------------------------------------------- #


def exception_problem(value: Any) -> Optional[str]:
    """Return what is wrong with one exception, or None. Its path is empty for a finding that names no file."""
    problem = text_fields_problem(value, (AUDIT_FIELD, TEXT_FIELD, REASON_FIELD))
    if problem:
        return problem
    path = value.get(PATH_FIELD)
    if not isinstance(path, str):
        return f"the value has no text {PATH_FIELD}, which is empty for a finding without a file"
    return None if stays_inside(path) else f"the value's {PATH_FIELD} leaves the audited folder"


def exceptions_of(value: Any) -> Tuple[List[dict], List[str]]:
    """Give the exceptions of a list that are in the form, each with only its fields, and one problem for each that is not or for a value that is no list."""
    return entries_in_form(value, EXCEPTION_NAME, EXCEPTION_FIELDS, exception_problem)


def read_exceptions(target_folder: Path) -> Tuple[List[dict], List[str]]:
    """Read the exceptions of a module or an engine, giving none and no problem when it has no exceptions file."""
    return read_audit_file(target_folder, AUDIT_EXCEPTIONS_FILE, exceptions_of)


def exception_covers(exception: Mapping[str, str], audit: str, path: str, message: str) -> bool:
    """Tell whether an exception covers a finding: the same audit and file, and the same whole message, whatever lines the message names."""
    same_place = exception[AUDIT_FIELD] == audit and exception[PATH_FIELD] == path
    return same_place and without_lines(exception[TEXT_FIELD]) == without_lines(message)
