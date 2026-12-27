"""atlas.py: create an atlas and keep its tasks, its log, and its status.

Usage:
  engine.py run [--profile <folder>] <module path> atlas create --folder <atlas folder> --name <name> --project <project> [--module]
  engine.py run [--profile <folder>] <module path> atlas task add <name> [--in <epic>] [--epic] [--goal <text>] [--scope <text>] [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas task move <task> [--to <epic>] [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas status <task> <status> [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas log <text> [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas show [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas verify [--atlas <folder>]
  engine.py run [--profile <folder>] <module path> atlas orientation

The profile is the session's, which the entry script's `--profile` sets. The atlas is the folder that `--atlas` names, else the working folder, and either one must be an atlas: a folder whose profile names a project for this module. Its settings are those of the profile with the atlas's own profile laid over it. A task or an epic is named by its numbers from the top, such as `2/1`. For a type of record that the map stores outside, the action goes to the tooling that the map names as {"module": <path>, "script": <script name>}, a script of a loaded module whose folder the path reaches from the atlas's .profile/ folder, that takes the same action and arguments and exits 3 when it lacks the action. `orientation` prints the status of the working folder, and a line that says to read its handoff, when it is an atlas, and nothing otherwise. The script exits 2 when it refuses, 1 when a verification finds problems or a tooling fails, and 3 when an outside type has no tooling or its tooling lacks the action.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Tuple

from baseline.file_names import MODULE_FILE_NAME
from baseline.features.profiles.profile_file import resolve_path
from baseline.features.entry.scripts.run import ScriptRunError, script_path_of, session_brand
from baseline.features.entry.script_output import say
from baseline.features.entry.script_session import ScriptProfile
from lib.files.files import once_closed, write_whole
from lib.names.names import is_valid_path_name, real_path
from lib.runs.process_tree import run_within
from lib.runs.runs import RUN_WORD, entry_script_path
from lib.runs.text_streams import STREAM_ENCODING, with_stream_encoding

from ..atlas_creation import FILE_TEMPLATE_NAMES, README_NAME, ROOT_TEMPLATE_NAMES, CreateRequest, create_atlas, render_template, table_cell
from ..atlas_map import HANDOFF_TYPE, LOG_TYPE, STORE_OUTSIDE, TASKS_TYPE, entry_problems, local_path_of, outside_types
from ..atlas_settings import Refusal, Settings, find_atlas_folder, is_atlas_folder, project_profile_folder_of, read_settings, script_places
from ..atlas_tasks import CARD_NAME, CARD_STATUS_LINE, NUMBERED_FOLDER, TASK_BOARD_NAME, TASK_NAME_FORM, atlas_status, numbered_folders, read_tasks, render_task_board, task_tree_problems

# TYPES ---------------------------------------------------------------- #


@dataclass
class Atlas:
    """One atlas: its folder, the settings in effect for it, and where the script works from."""

    folder: Path
    settings: Settings
    places: ScriptProfile


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "atlas"
ACTION_TYPES = {"log": LOG_TYPE, "show": TASKS_TYPE, "status": TASKS_TYPE, "task": TASKS_TYPE}
# The options that name the atlas, which a tooling is given in its own form.
PLACE_OPTIONS = ("--atlas",)
TOOLING_TIMEOUT_SECONDS = 120
PROBLEMS_EXIT_CODE = 1
REFUSAL_EXIT_CODE = 2
LACKS_EXIT_CODE = 3

# HELPERS - TASKS ---------------------------------------------------------------- #


def tasks_folder_of(atlas: Atlas) -> Path:
    """Give the folder of the tasks, or refuse when the map has no local place for them."""
    folder = local_path_of(atlas.folder, atlas.settings.records, TASKS_TYPE)
    if folder is None:
        raise Refusal(f"the map has no local place for the type {TASKS_TYPE}")
    return folder


def next_number(parent: Path) -> int:
    """Give the number after the highest one among the numbered folders of a parent."""
    return max([number for number, _name, _folder in numbered_folders(parent)], default=0) + 1


def check_task_name(name: str) -> str:
    """Refuse a name that is not lowercase letters and digits joined by single hyphens, and give it trimmed."""
    trimmed = name.strip()
    if not is_valid_path_name(trimmed):
        raise Refusal(f"{name!r} cannot be the name of a task: {TASK_NAME_FORM}")
    return trimmed


def resolve_reference(tasks_folder: Path, reference: str) -> Path:
    """Find the folder that a reference of numbers from the top names, such as `2/1`."""
    current = tasks_folder
    for part in reference.strip("/").split("/"):
        if not part.isdigit():
            raise Refusal(f"{reference!r} is not numbers from the top, such as 2/1")
        matches = [folder for number, _name, folder in numbered_folders(current) if number == int(part)]
        if not matches:
            raise Refusal(f"no task or epic {reference!r}: nothing is numbered {part} in {current.name}")
        current = matches[0]
    return current


def resolve_epic(tasks_folder: Path, reference: Optional[str]) -> Path:
    """Give the folder a task goes into: the tasks folder, or an epic."""
    if not reference:
        return tasks_folder
    folder = resolve_reference(tasks_folder, reference)
    if (folder / CARD_NAME).is_file():
        raise Refusal(f"{reference!r} is a task, and only an epic holds tasks")
    return folder


def write_task_board(atlas: Atlas) -> None:
    """Write the generated task board of the tasks folder."""
    folder = tasks_folder_of(atlas)
    write_whole(folder / TASK_BOARD_NAME, render_task_board(read_tasks(folder), atlas.settings.statuses))


def check_status(atlas: Atlas, status: str) -> None:
    """Refuse a status that the option `statuses` does not list."""
    if status not in atlas.settings.statuses:
        raise Refusal(f"{status!r} is not a status: the statuses are {', '.join(atlas.settings.statuses)}")


# HELPERS - TOOLING ---------------------------------------------------------------- #


def tooling_arguments(argv: List[str]) -> List[str]:
    """Give the action's arguments without the options that name the atlas."""
    kept: List[str] = []
    skip_next = False
    for argument in argv:
        if skip_next:
            skip_next = False
        elif argument in PLACE_OPTIONS:
            skip_next = True
        elif not argument.startswith(tuple(f"{option}=" for option in PLACE_OPTIONS)):
            kept.append(argument)
    return kept


def tooling_text(tooling: object) -> str:
    """Give a tooling as its messages show it."""
    return json.dumps(tooling, sort_keys=True, ensure_ascii=False)


def tooling_module(atlas: Atlas, tooling: object) -> Tuple[str, str]:
    """Give the module folder and the script name of a tooling written as {"module": <path>, "script": <script name>}, the path resolved from the atlas's profile folder, or refuse when the folder holds no module.json."""
    module_path = tooling.get("module") if isinstance(tooling, dict) else None
    script_name = tooling.get("script") if isinstance(tooling, dict) else None
    if not isinstance(module_path, str) or not module_path.strip() or not isinstance(script_name, str) or not script_name.strip():
        raise Refusal(f"the tooling {tooling_text(tooling)} is not written as {{\"module\": <path>, \"script\": <script name>}}")
    profile = project_profile_folder_of(atlas.folder)
    folder = real_path(resolve_path(module_path.strip(), str(profile), atlas.places.home_folder, atlas.places.engine_root))
    if not (Path(folder) / MODULE_FILE_NAME).is_file():
        raise Refusal(f"the tooling {tooling_text(tooling)} names {folder}, which holds no {MODULE_FILE_NAME}")
    return folder, script_name.strip()


def tooling_command(atlas: Atlas, tooling: object, arguments: List[str], environ: Mapping[str, str]) -> List[str]:
    """Build the words that start a tooling through the engine's entry script, or refuse when its folder holds no module.json or it has no such script."""
    folder, script_name = tooling_module(atlas, tooling)
    try:
        script_path_of(folder, script_name, atlas.places.engine_root, session_brand(None, environ))
    except ScriptRunError as error:
        raise Refusal(f"the tooling {tooling_text(tooling)} cannot start: {error}") from error
    return [sys.executable, entry_script_path(atlas.places.engine_root), RUN_WORD, folder, script_name, *arguments, "--atlas", str(atlas.folder)]


def hand_to_tooling(atlas: Atlas, type_name: str, arguments: List[str], environ: Mapping[str, str]) -> int:
    """Hand an action to the tooling of an outside type, print its compact result, and give the exit code."""
    entry = atlas.settings.records[type_name]
    action = arguments[0]
    tooling = entry.get("tooling")
    if not tooling:
        print(f"The type {type_name} is stored outside ({entry.get('where', 'no place named')}), and the map names no tooling for it, so the action {action} was not done.")
        return LACKS_EXIT_CODE
    command = tooling_command(atlas, tooling, arguments, environ)
    try:
        result = run_within(command, TOOLING_TIMEOUT_SECONDS, own_session=False, env=with_stream_encoding(environ), encoding=STREAM_ENCODING, errors="replace")
    except subprocess.TimeoutExpired:
        print(f"The tooling {tooling_text(tooling)} of the type {type_name} did not finish within {TOOLING_TIMEOUT_SECONDS} seconds.")
        return PROBLEMS_EXIT_CODE
    except OSError as error:
        print(f"The tooling {tooling_text(tooling)} of the type {type_name} did not start: {error}")
        return PROBLEMS_EXIT_CODE
    if result.returncode == LACKS_EXIT_CODE:
        print(f"The tooling {tooling_text(tooling)} of the type {type_name} lacks the action {action}, so it was not done.")
        return LACKS_EXIT_CODE
    if result.stdout:
        print(result.stdout.rstrip("\n"))
    if result.returncode != 0:
        print(f"The tooling {tooling_text(tooling)} failed with exit code {result.returncode}: {result.stderr.strip()}")
        return PROBLEMS_EXIT_CODE
    return 0


# HELPERS - VERIFY ---------------------------------------------------------------- #


def tooling_problems(atlas: Atlas, environ: Mapping[str, str]) -> List[str]:
    """List the outside types whose named tooling cannot start."""
    problems = []
    for name, entry in outside_types(atlas.settings.records):
        if entry.get("tooling"):
            try:
                tooling_command(atlas, entry["tooling"], [], environ)
            except Refusal as refusal:
                problems.append(f"the type {name}: {refusal}")
    return problems


def places_problems(atlas: Atlas) -> List[str]:
    """List the local types whose place no table row of the atlas's `README.md` names."""
    readme = atlas.folder / README_NAME
    if not readme.is_file():
        return []
    table = "\n".join(line for line in readme.read_text(encoding="utf-8").splitlines() if line.startswith("|"))
    problems = []
    for name, entry in atlas.settings.records.items():
        if local_path_of(atlas.folder, atlas.settings.records, name) is None:
            continue
        path = entry["path"].rstrip("/")
        if not any(f"`{table_cell(form)}`" in table for form in (path, f"{path}/")):
            problems.append(f"the table in {README_NAME} does not name {path}, the place of the type {name}")
    return problems


def structure_problems(atlas: Atlas, environ: Mapping[str, str]) -> List[str]:
    """List every problem of the atlas's own structure and of its map."""
    records = atlas.settings.records
    problems = [f"{name} is missing" for name in ROOT_TEMPLATE_NAMES if not (atlas.folder / name).is_file()]
    problems.extend(entry_problems(atlas.folder, records))
    problems.extend(places_problems(atlas))
    problems.extend(tooling_problems(atlas, environ))
    tasks = local_path_of(atlas.folder, records, TASKS_TYPE)
    if tasks is not None:
        if not tasks.is_dir():
            problems.append(f"the tasks folder {tasks.name} is missing")
        else:
            problems.extend(task_tree_problems(tasks, atlas.settings.statuses))
            current = tasks / TASK_BOARD_NAME
            expected = render_task_board(read_tasks(tasks), atlas.settings.statuses)
            if not current.is_file() or current.read_text(encoding="utf-8") != expected:
                problems.append(f"{tasks.name}/{TASK_BOARD_NAME} is missing or out of date: a task action writes it again")
    for type_name in FILE_TEMPLATE_NAMES:
        path = local_path_of(atlas.folder, records, type_name)
        if path is not None and not path.is_file():
            problems.append(f"the {type_name} file {path.name} is missing")
    return problems


# HELPERS - ARGUMENTS ---------------------------------------------------------------- #


def parse_arguments(argv: List[str]) -> argparse.Namespace:
    """Read the command line."""
    atlas_options = argparse.ArgumentParser(add_help=False)
    atlas_options.add_argument("--atlas", help="the atlas's folder")
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Create an atlas and keep its tasks, its log, and its status.")
    actions = parser.add_subparsers(dest="action", required=True)

    create = actions.add_parser("create", help="create an atlas with its profile")
    create.add_argument("--folder", required=True, help="the atlas's own folder, new or empty, whose parent exists")
    create.add_argument("--name", required=True, help="the atlas's name, a label written into its profile")
    create.add_argument("--project", required=True, help="the project that the atlas tracks")
    create.add_argument("--module", action="store_true", help="give the atlas a module of its own")
    task = actions.add_parser("task", help="add a task or an epic, or move one")
    task_actions = task.add_subparsers(dest="task_action", required=True)
    add = task_actions.add_parser("add", parents=[atlas_options], help="add a task, or an epic with --epic")
    add.add_argument("name")
    add.add_argument("--in", dest="within", help="the epic to add it to, by its numbers")
    add.add_argument("--epic", action="store_true", help="make an epic, which holds tasks")
    add.add_argument("--goal", default="")
    add.add_argument("--scope", default="")
    move = task_actions.add_parser("move", parents=[atlas_options], help="move a task or an epic into an epic, or to the top")
    move.add_argument("reference", help="the task's numbers from the top")
    move.add_argument("--to", help="the epic to move it to, by its numbers; none means the top")
    status = actions.add_parser("status", parents=[atlas_options], help="change a task's status")
    status.add_argument("reference", help="the task's numbers from the top")
    status.add_argument("status")
    log = actions.add_parser("log", parents=[atlas_options], help="write to the log")
    log.add_argument("text")
    actions.add_parser("show", parents=[atlas_options], help="print the status of the atlas")
    actions.add_parser("verify", parents=[atlas_options], help="verify the atlas's structure")
    actions.add_parser("orientation", help="print the status of the working folder when it is an atlas, and nothing for any other")
    return parser.parse_args(argv)


# CORE - ACTIONS ---------------------------------------------------------------- #


def add_task(atlas: Atlas, arguments: argparse.Namespace) -> Path:
    """Add a task with its card, or an epic, under the tasks folder or an epic."""
    name = check_task_name(arguments.name)
    parent = resolve_epic(tasks_folder_of(atlas), arguments.within)
    folder = parent / f"{next_number(parent)} {name}"
    if arguments.epic:
        folder.mkdir(parents=True)
    else:
        card = render_template(CARD_NAME, name=name, status=atlas.settings.statuses[0], goal=arguments.goal, scope=arguments.scope)
        write_whole(folder / CARD_NAME, card)
    write_task_board(atlas)
    return folder


def move_task(atlas: Atlas, arguments: argparse.Namespace) -> Path:
    """Move a task or an epic into an epic, or to the top, under the next number of its new parent."""
    tasks = tasks_folder_of(atlas)
    source = resolve_reference(tasks, arguments.reference)
    target = resolve_epic(tasks, arguments.to)
    if target == source or source in target.parents:
        raise Refusal("a task or an epic cannot move into itself")
    if target == source.parent:
        raise Refusal(f"{arguments.reference!r} is already there")
    name = NUMBERED_FOLDER.match(source.name).group(2)
    destination = target / f"{next_number(target)} {name}"
    try:
        once_closed(lambda: source.rename(destination))
    except OSError as error:
        raise Refusal(f"{arguments.reference!r} could not be moved: {error}") from error
    write_task_board(atlas)
    return destination


def change_status(atlas: Atlas, arguments: argparse.Namespace) -> Path:
    """Write a new status on a task's card."""
    check_status(atlas, arguments.status)
    folder = resolve_reference(tasks_folder_of(atlas), arguments.reference)
    card = folder / CARD_NAME
    if not card.is_file():
        raise Refusal(f"{arguments.reference!r} is an epic, and only a task has a status")
    text = card.read_text(encoding="utf-8")
    if not CARD_STATUS_LINE.search(text):
        raise Refusal(f"the card of {arguments.reference!r} has no status line")
    write_whole(card, CARD_STATUS_LINE.sub(lambda found: found.group(1) + arguments.status, text, count=1))
    write_task_board(atlas)
    return folder


def write_log(atlas: Atlas, text: str) -> str:
    """Append one entry with the time to the log, and give the entry."""
    log = local_path_of(atlas.folder, atlas.settings.records, LOG_TYPE)
    if log is None:
        raise Refusal(f"the map has no local place for the type {LOG_TYPE}")
    if not text.strip():
        raise Refusal("the log entry is empty")
    entry = f"- {datetime.now().strftime('%Y-%m-%d %H:%M')} " + text.strip().replace("\n", "\n  ")
    existing = log.read_text(encoding="utf-8") if log.is_file() else render_template(FILE_TEMPLATE_NAMES[LOG_TYPE])
    separator = "" if existing.endswith("\n") or not existing else "\n"
    write_whole(log, existing + separator + entry + "\n")
    return entry


def show_status(atlas: Atlas) -> str:
    """Give the status of the atlas."""
    return atlas_status(atlas.folder, atlas.settings.project, atlas.settings.statuses, atlas.settings.records)


def handoff_line(atlas: Atlas) -> str:
    """Give the line that tells a new session to read the handoff, or nothing when the atlas has no such file."""
    records = atlas.settings.records
    handoff = local_path_of(atlas.folder, records, HANDOFF_TYPE)
    if handoff is None or not handoff.is_file():
        return ""
    return f"Handoff: {records[HANDOFF_TYPE]['path']}. Read it before the first work.\n"


def verify_atlas(atlas: Atlas, arguments: List[str], environ: Mapping[str, str]) -> int:
    """Print the problems of the atlas, hand `verify` to each distinct tooling of the outside types, and give the exit code."""
    problems = structure_problems(atlas, environ)
    for problem in problems:
        print(f"Problem: {problem}")
    code = PROBLEMS_EXIT_CODE if problems else 0
    handed = set()
    for type_name, entry in outside_types(atlas.settings.records):
        if tooling_text(entry.get("tooling")) in handed:
            continue
        handed.add(tooling_text(entry.get("tooling")))
        try:
            code = max(code, hand_to_tooling(atlas, type_name, arguments, environ))
        except Refusal:
            code = max(code, PROBLEMS_EXIT_CODE)
    if code == 0:
        print("The atlas is sound.")
    return code


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def load_atlas(given: Optional[str], places: ScriptProfile, working_folder: Path) -> Atlas:
    """Find the atlas and read the settings in effect for it, with its own profile laid over."""
    folder = find_atlas_folder(given, places, working_folder)
    return Atlas(folder, read_settings(places, folder), places)


def run_create(arguments: argparse.Namespace, places: ScriptProfile, settings: Settings, environ: Mapping[str, str]) -> int:
    """Create the atlas, print each line of adding its profile on the error stream, and print where it is."""
    request = CreateRequest(arguments.folder, arguments.name, arguments.project, arguments.module)
    folder, lines = create_atlas(request, settings, places, environ)
    for line in lines:
        say(SCRIPT_NAME, line)
    print(f"Created the atlas {folder}")
    return 0


def run_orientation(folder: str, places: ScriptProfile) -> int:
    """Print the status of the folder (the working folder), and where its handoff is, when it is an atlas, and nothing otherwise."""
    atlas_folder = Path(folder).resolve()
    if is_atlas_folder(atlas_folder, places):
        atlas = Atlas(atlas_folder, read_settings(places, atlas_folder), places)
        print(show_status(atlas))
        print(handoff_line(atlas), end="")
    return 0


def run_atlas_action(arguments: argparse.Namespace, argv: List[str], atlas: Atlas, environ: Mapping[str, str]) -> int:
    """Do the action on the atlas, or hand it to the tooling when its type of record is stored outside."""
    type_name = ACTION_TYPES.get(arguments.action)
    entry: Dict = atlas.settings.records.get(type_name or "", {})
    if entry.get("store") == STORE_OUTSIDE:
        return hand_to_tooling(atlas, type_name, tooling_arguments(argv), environ)
    if arguments.action == "task" and arguments.task_action == "add":
        print(f"Added {add_task(atlas, arguments).relative_to(atlas.folder).as_posix()}")
    elif arguments.action == "task":
        print(f"Moved to {move_task(atlas, arguments).relative_to(atlas.folder).as_posix()}")
    elif arguments.action == "status":
        print(f"Set the status of {change_status(atlas, arguments).relative_to(atlas.folder).as_posix()} to {arguments.status}")
    elif arguments.action == "log":
        print(f"Logged {write_log(atlas, arguments.text)}")
    elif arguments.action == "show":
        print(show_status(atlas))
    else:
        return verify_atlas(atlas, tooling_arguments(argv), environ)
    return 0


def main(argv: Optional[List[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run one action and give its exit code, printing a refusal on the error stream."""
    argv = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    arguments = parse_arguments(argv)
    working_folder = Path.cwd()
    try:
        places = script_places(environ)
        settings = read_settings(places)
        if arguments.action == "create":
            return run_create(arguments, places, settings, environ)
        if arguments.action == "orientation":
            return run_orientation(os.getcwd(), places)
        atlas = load_atlas(arguments.atlas, places, working_folder)
        return run_atlas_action(arguments, argv, atlas, environ)
    except Refusal as refusal:
        say(SCRIPT_NAME, str(refusal))
        return REFUSAL_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
