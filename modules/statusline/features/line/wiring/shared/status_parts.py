"""Last connector: writes the parts file of the status line from the built-in groups, the parts that modules handed, and the option that chooses the groups."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Sequence

from lib.forms.handed import handed_forms
from lib.forms.status_line_part import STATUS_LINE_PART, status_line_part_problem
from lib.options.settings_file import add_issue, read_group

from ... import status_parts_file
from ...status_line import BUILTIN_GROUPS

# CONSTANTS ---------------------------------------------------------------- #

OPTION_GROUP = "line"
GROUPS_OPTION = "groups"

# HELPERS ---------------------------------------------------------------- #


def handed_groups(context, taken: Sequence[str]) -> List[Dict[str, str]]:
    """Give each group handed as a part for the status line, in the order handed. A value that is no part, and a part whose name is a built-in group's or an earlier part's, is an issue and is left out."""
    parts, problems = handed_forms(context.handoffs, STATUS_LINE_PART, status_line_part_problem)
    for problem in problems:
        add_issue(context, f"{problem}, so it is left out")
    groups: List[Dict[str, str]] = []
    for part in parts:
        if part["name"] in taken or part["name"] in [group["name"] for group in groups]:
            add_issue(context, f"the group {part['name']} is handed as a part for the status line more than once, or is a built-in group, so the later one is left out")
        else:
            groups.append({"name": part["name"], "command": part["command"]})
    return groups


def chosen_names(context, available: Sequence[str]) -> List[str]:
    """Give the names of the groups to show, in the order of the groups: every one for an empty option, else those it names. A name that is no group is an issue, and an option that is no list of texts is an issue and shows every group."""
    options, _defaults = read_group(context, OPTION_GROUP)
    option: Any = options.get(GROUPS_OPTION)
    if not isinstance(option, list) or not all(isinstance(item, str) for item in option):
        add_issue(context, f"the option {OPTION_GROUP}.{GROUPS_OPTION} is not a list of texts, so every group shows")
        return list(available)
    for name in option:
        if name not in available:
            add_issue(context, f"the option {OPTION_GROUP}.{GROUPS_OPTION} names {name}, which is no group, so it is left out")
    return [name for name in available if name in option] if option else list(available)


# CORE - LAST CONNECTOR ---------------------------------------------------------------- #


def write_status_parts(context) -> None:
    """Write the parts file: the chosen groups in order, the built-in ones, then the handed ones, with the wired folder and the brand of the run."""
    handed = handed_groups(context, list(BUILTIN_GROUPS))
    commands = {group["name"]: group["command"] for group in handed}
    groups = [{"name": name, **({"command": commands[name]} if name in commands else {})} for name in chosen_names(context, [*BUILTIN_GROUPS, *commands])]
    status_parts = status_parts_file.StatusParts(groups, str(context.writer.wired_folder), context.brand)
    context.writer.write(context.places.wired_module_file(context.module_key, status_parts_file.PARTS_FILE_NAME), status_parts_file.render_parts(status_parts))
