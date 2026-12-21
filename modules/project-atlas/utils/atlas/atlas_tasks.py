"""The tasks of an atlas: its numbered task and epic folders, the status on each card, the generated task list, and the status report."""

# IMPORTS ---------------------------------------------------------------- #

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from lib.files.python_file import load_python_file
from lib.names.names import is_valid_path_name

atlas_map = load_python_file(Path(__file__).resolve().parent / "atlas_map.py", once=True)
TASKS_TYPE = atlas_map.TASKS_TYPE
local_path_of = atlas_map.local_path_of
outside_types = atlas_map.outside_types

# TYPES ---------------------------------------------------------------- #


@dataclass
class TaskNode:
    """A task (with a status) or an epic (with none) of the tasks folder, with its children."""

    number: int
    name: str
    folder: Path
    status: Optional[str]
    children: List["TaskNode"] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

README_NAME = "README.md"
NUMBERED_FOLDER = re.compile(r"^(\d+) (\S.*)$")
TASK_NAME_FORM = "the name is lowercase letters and digits joined by single hyphens, such as prepare-the-swap-day"
CARD_STATUS_LINE =re.compile(r"^(- \*\*Status:\*\* ).*$", re.MULTILINE)
CARD_STATUS_VALUE = re.compile(r"^- \*\*Status:\*\* *(.*?) *$", re.MULTILINE)

# HELPERS - TASKS ---------------------------------------------------------------- #


def read_card_status(card: Path) -> Optional[str]:
    """Read the status written on a card, or None when the card has none."""
    try:
        found = CARD_STATUS_VALUE.search(card.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return found.group(1) if found else None


def numbered_folders(parent: Path) -> List[Tuple[int, str, Path]]:
    """List the folders of a parent that are named `<n> <name>`, by number."""
    if not parent.is_dir():
        return []
    found = []
    for item in parent.iterdir():
        match = NUMBERED_FOLDER.match(item.name)
        if item.is_dir() and match:
            found.append((int(match.group(1)), match.group(2), item))
    return sorted(found, key=lambda entry: (entry[0], entry[1]))


def read_tasks(parent: Path) -> List[TaskNode]:
    """Read the tasks and epics under a folder: a folder with a card is a task, and one without is an epic."""
    nodes = []
    for number, name, folder in numbered_folders(parent):
        card = folder / README_NAME
        if card.is_file():
            nodes.append(TaskNode(number, name, folder, read_card_status(card) or ""))
        else:
            nodes.append(TaskNode(number, name, folder, None, read_tasks(folder)))
    return nodes


def flatten_tasks(nodes: List[TaskNode], prefix: str = "") -> List[Tuple[str, TaskNode]]:
    """List every task and epic with its label of numbers from the top, depth first."""
    flat: List[Tuple[str, TaskNode]] = []
    for node in nodes:
        label = f"{prefix}{node.number}"
        flat.append((label, node))
        flat.extend(flatten_tasks(node.children, f"{label}/"))
    return flat


def task_tree_problems(parent: Path, statuses: List[str], label: str = "") -> List[str]:
    """List what is wrong in the tasks and epics under a folder: a stray folder, a repeated number, a card with a status that is not listed."""
    problems = []
    seen: Dict[int, str] = {}
    for item in sorted(parent.iterdir(), key=lambda entry: entry.name) if parent.is_dir() else []:
        if not item.is_dir():
            continue
        match = NUMBERED_FOLDER.match(item.name)
        if not match:
            problems.append(f"{label}{item.name}: a folder of tasks holds folders named <n> <name> only")
            continue
        if not is_valid_path_name(match.group(2)):
            problems.append(f"{label}{item.name}: the name of a task folder is not in its form: {TASK_NAME_FORM}")
        number = int(match.group(1))
        if number in seen:
            problems.append(f"{label}{item.name}: the number {number} is already used by {seen[number]}")
        seen[number] = item.name
        card = item / README_NAME
        if card.is_file():
            status = read_card_status(card)
            if status is None:
                problems.append(f"{label}{item.name}: the card has no status")
            elif status not in statuses:
                problems.append(f"{label}{item.name}: the status {status!r} is not one of {', '.join(statuses)}")
        else:
            problems.extend(task_tree_problems(item, statuses, f"{label}{item.name}/"))
    return problems


# CORE - REPORTS ---------------------------------------------------------------- #


def render_task_list(nodes: List[TaskNode], statuses: List[str]) -> str:
    """Render the content of the generated tasks file: the tasks that are next, then every task and epic."""
    flat = flatten_tasks(nodes)
    first = statuses[0] if statuses else None
    lines = ["# Tasks", "", "This file is generated by the atlas script. A change made here is lost.", "", "## Next", ""]
    upcoming = [f"- {label} {node.name}" for label, node in flat if node.status is not None and node.status == first]
    lines.extend(upcoming or ["- Nothing is waiting."])
    lines.extend(["", "## All tasks", ""])
    for label, node in flat:
        indent = "  " * label.count("/")
        status = "" if node.status is None else f": {node.status or 'no status'}"
        lines.append(f"{indent}- {label.split('/')[-1]} {node.name}{status}")
    if not flat:
        lines.append("- No tasks yet.")
    return "\n".join(lines) + "\n"


def render_status(atlas_name: str, project: str, nodes: List[TaskNode], statuses: List[str], outside: List[Tuple[str, dict]]) -> str:
    """Render the status of an atlas: its project, the number of tasks in each status, the tasks that are next, and where the outside records live."""
    tasks = [(label, node) for label, node in flatten_tasks(nodes) if node.status is not None]
    lines = [f"Atlas: {atlas_name}", f"Project: {project or atlas_name}", f"Tasks: {len(tasks)}"]
    for status in statuses:
        lines.append(f"- {status}: {sum(1 for _label, node in tasks if node.status == status)}")
    unknown = sum(1 for _label, node in tasks if node.status not in statuses)
    if unknown:
        lines.append(f"- not a known status: {unknown}")
    upcoming = [f"{label} {node.name}" for label, node in tasks if statuses and node.status == statuses[0]]
    lines.append("Next: " + (", ".join(upcoming) if upcoming else "nothing is waiting"))
    for name, entry in outside:
        lines.append(f"Outside: {name}: {entry.get('where', 'no place named')} ({entry.get('form', 'no form named')})")
    return "\n".join(lines)


def atlas_status(folder: Path, project: str, statuses: List[str], records: Dict[str, dict]) -> str:
    """Give the status of the atlas in a folder, from its map: the tasks are read when the map keeps them in the atlas."""
    tasks = local_path_of(folder, records, TASKS_TYPE)
    nodes = read_tasks(tasks) if tasks is not None else []
    return render_status(Path(folder).name, project, nodes, statuses, outside_types(records))
