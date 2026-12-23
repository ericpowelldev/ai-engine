"""The files of a module's or an engine's `audit/` folder: each one a JSON list of entries, read into the entries that are in their form and one problem for each that is not."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple

from lib.documents.documents import read_json_document

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_FOLDER = Path("audit")

# CORE - AUDIT FOLDER ---------------------------------------------------------------- #


def entries_in_form(value: Any, entry_name: str, fields: Sequence[str], problem_of: Callable[[Any], Optional[str]]) -> Tuple[List[dict], List[str]]:
    """Give the entries of a list that are in their form, each with only the fields of the form, and one problem for each entry that is not or for a value that is no list."""
    if not isinstance(value, list):
        return [], [f"the {entry_name}s are not a list"]
    entries: List[dict] = []
    problems: List[str] = []
    for position, entry in enumerate(value, start=1):
        problem = problem_of(entry)
        if problem:
            problems.append(f"{entry_name} {position}: {problem}")
        else:
            entries.append({field: entry[field] for field in fields if field in entry})
    return entries, problems


def read_audit_file(target_folder: Path, file: Path, entries_of: Callable[[Any], Tuple[List[dict], List[str]]]) -> Tuple[List[dict], List[str]]:
    """Read one file of the audit folder of a module or an engine, giving no entry and no problem when there is no such file."""
    path = Path(target_folder) / file
    if not path.is_file():
        return [], []
    value, problem = read_json_document(path)
    return ([], [f"{file.as_posix()} {problem}"]) if problem else entries_of(value)
