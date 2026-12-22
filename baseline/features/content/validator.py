"""Load a module's validator file by its path and run it on one item."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional, Tuple

from baseline.features.modules.module_code import import_module_file

# CORE - ENTRY VALIDATORS ---------------------------------------------------------------- #


def load_validator(path: Path) -> Tuple[Optional[Callable], Optional[str]]:
    """Load `validate` from a Python file of a module, which can import other files of its module, giving the function or a problem text."""
    try:
        module = import_module_file(path)
    except (Exception, SystemExit) as error:  # a validator is outside code, and any failure to load is reported
        return None, f"validator failed to load: {error!r}"
    function = getattr(module, "validate", None)
    if not callable(function):
        return None, "validator has no validate function"
    return function, None


def run_validator(function: Callable, path: Path, limits: dict) -> Tuple[List[dict], List[str]]:
    """Run a validator on one item, giving its entries and problems, or a problem when it fails."""
    try:
        entries, problems = function(path, limits)
        entries = list(entries)
        problems = [str(problem) for problem in problems]
    except (Exception, SystemExit) as error:  # a validator is outside code, and any failure is reported
        return [], [f"validator failed: {error!r}"]
    valid = []
    for entry in entries:
        named = isinstance(entry, dict) and isinstance(entry.get("name"), str) and entry["name"]
        if named and isinstance(entry.get("fields"), dict):
            valid.append(entry)
        else:
            problems.append("validator returned an entry without a name and fields")
    return valid, problems
