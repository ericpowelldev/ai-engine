"""Last connector: writes the parts file of the status line from the built-in groups, the parts that modules handed, and the option that chooses the groups."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

from lib.files.python_file import load_python_file
from lib.forms.handed import handed_forms
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem

# CONSTANTS ---------------------------------------------------------------- #

STATUS_FOLDER = Path(__file__).resolve().parents[2] / "utils" / "status"
PARTS_FILE_MODULE = "status_parts_file"
GROUPS_OPTION = "groups"

# HELPERS ---------------------------------------------------------------- #


def _status_file(name: str):
    """Load a file of the script folder, which owns the built-in groups and the form of the parts file. The folder is first on the import path while it loads, since its files import the parts file by name, which is taken out of the loaded modules again."""
    sys.path.insert(0, str(STATUS_FOLDER))
    try:
        return load_python_file(STATUS_FOLDER / f"{name}.py", f"session_status_line_{name}")
    finally:
        sys.path.remove(str(STATUS_FOLDER))
        sys.modules.pop(PARTS_FILE_MODULE, None)


def _source(context) -> str:
    """Name this module in an issue."""
    return f"module {context.module}"


def handed_groups(context, taken: Sequence[str]) -> List[Dict[str, str]]:
    """Give each group handed as a part for the status line, in the order handed. A value that is no part, and a part whose name is a built-in group's or an earlier part's, is an issue and is left out."""
    parts, problems = handed_forms(context.handoffs, STATUS_LINE_PART, status_line_part_problem)
    for problem in problems:
        context.issues.add(_source(context), f"{problem}, so it is left out")
    groups: List[Dict[str, str]] = []
    for part in parts:
        if part["name"] in taken or part["name"] in [group["name"] for group in groups]:
            context.issues.add(_source(context), f"the group {part['name']} is handed as a part for the status line more than once, or is a built-in group, so the later one is left out")
        else:
            groups.append({"name": part["name"], "command": part["command"]})
    return groups


def chosen_names(context, available: Sequence[str]) -> List[str]:
    """Give the names of the groups to show, in the order of the groups: every one for an empty option, else those it names. A name that is no group is an issue, and an option that is no list of texts is an issue and shows every group."""
    option: Any = context.options.get(GROUPS_OPTION)
    if not isinstance(option, list) or not all(isinstance(item, str) for item in option):
        context.issues.add(_source(context), f"the option {GROUPS_OPTION} is not a list of texts, so every group shows")
        return list(available)
    for name in option:
        if name not in available:
            context.issues.add(_source(context), f"the option {GROUPS_OPTION} names {name}, which is no group, so it is left out")
    return [name for name in available if name in option] if option else list(available)


# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def write_status_parts(context) -> None:
    """Write the parts file: the chosen groups in order, the built-in ones first, with the wired folder and the brand of the run."""
    parts_file = _status_file(PARTS_FILE_MODULE)
    builtin = list(_status_file("status_line").BUILTIN_GROUPS)
    handed = handed_groups(context, builtin)
    commands = {group["name"]: group["command"] for group in handed}
    groups = [{"name": name, **({"command": commands[name]} if name in commands else {})} for name in chosen_names(context, builtin + list(commands))]
    status_parts = parts_file.StatusParts(groups, str(context.writer.wired_folder), context.brand)
    context.writer.write(parts_file.parts_file_path(context.module), parts_file.render_parts(status_parts))
