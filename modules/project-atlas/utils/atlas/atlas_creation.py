"""Creating an atlas: a new folder with its profile, a module of its own only when one is wanted, its entry documents, its log, and the places of its local records, with its profile added to the engine's known profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import List, Mapping, Optional

from baseline.creating.module import create_module, folder_problem, remove_written
from baseline.creating.profile import create_project_profile
from baseline.file_names import PROJECT_MODULE_FOLDER_NAME
from baseline.launching.path_entry import this_machine
from baseline.launching.ready import ready_profile
from baseline.profiles.known import is_known_folder, list_known_profiles
from baseline.profiles.profile_file import path_text
from baseline.scripts.script_session import ScriptProfile
from lib.files.files import write_whole
from lib.files.python_file import load_python_file
from lib.names.names import is_valid_path_name

atlas_map = load_python_file(Path(__file__).resolve().parent / "atlas_map.py", once=True)
LOG_TYPE = atlas_map.LOG_TYPE
NOTES_TYPE = atlas_map.NOTES_TYPE
TASKS_TYPE = atlas_map.TASKS_TYPE
local_path_of = atlas_map.local_path_of
atlas_settings = load_python_file(Path(__file__).resolve().parent / "atlas_settings.py", once=True)
Refusal = atlas_settings.Refusal
Settings = atlas_settings.Settings
project_profile_folder_of = atlas_settings.project_profile_folder_of
atlas_tasks = load_python_file(Path(__file__).resolve().parent / "atlas_tasks.py", once=True)
README_NAME = atlas_tasks.README_NAME
render_task_list = atlas_tasks.render_task_list

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class CreateRequest:
    """What the architect asks of a new atlas: its name, the folder it goes in, its project, and whether it gets a module of its own."""

    name: str
    parent: str
    project: Optional[str]
    with_module: bool


# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_FOLDER = Path(__file__).resolve().parent / "template"
ENTRY_DOCUMENT_NAME = "AGENTS.md"
REMINDERS_NAME = "agent-reminders.md"
CARD_TEMPLATE_NAME = "card.md"
LOG_TEMPLATE_NAME = "log.md"
ROOT_TEMPLATE_NAMES = (README_NAME, ENTRY_DOCUMENT_NAME)

# HELPERS ---------------------------------------------------------------- #


def render_template(file_name: str, **values: str) -> str:
    """Fill a file of the template folder with values."""
    return Template((TEMPLATE_FOLDER / file_name).read_text(encoding="utf-8")).safe_substitute(values)


def check_name(name: str, folder: Path, engine_root: str) -> None:
    """Refuse a name that cannot name a profile, or that another known profile has already."""
    if not is_valid_path_name(name):
        raise Refusal(f"the name {name!r} must be lowercase letters and digits joined by single hyphens")
    known, _lines = list_known_profiles(Path(engine_root))
    profile = project_profile_folder_of(folder)
    taken = [entry for entry in known if entry.name == name and not is_known_folder([entry], str(profile))]
    if taken:
        raise Refusal(f"the known profile {taken[0].path} has the name {name!r} already")


def write_profile(folder: Path, name: str, project: str, module_folder: str, engine_root: str) -> None:
    """Write the atlas's profile: its name and description, and the load order entry of this module that names its project."""
    entry = {"path": path_text(module_folder, str(project_profile_folder_of(folder)), engine_root), "options": {"project": project}}
    create_project_profile(folder, name, f"The atlas of the project {project}.", [entry])


def write_own_module(folder: Path, name: str, engine_root: str) -> None:
    """Create the atlas's own module from the engine's template, introduced in the load order of the atlas's profile."""
    created = create_module(str(folder / PROJECT_MODULE_FOLDER_NAME), name, str(project_profile_folder_of(folder)), engine_root)
    if created.problems:
        raise Refusal("; ".join(created.problems))


def write_records(folder: Path, settings: Settings, name: str, project: str) -> None:
    """Write the entry documents, and the places of the local records with the notes' reminders, the log, and the generated task list."""
    for file_name in ROOT_TEMPLATE_NAMES:
        write_whole(folder / file_name, render_template(file_name, name=name, project=project))
    for type_name in settings.records:
        path = local_path_of(folder, settings.records, type_name)
        if path is not None and type_name != LOG_TYPE:
            path.mkdir(parents=True, exist_ok=True)
    notes = local_path_of(folder, settings.records, NOTES_TYPE)
    if notes is not None:
        write_whole(notes / REMINDERS_NAME, render_template(REMINDERS_NAME))
    log = local_path_of(folder, settings.records, LOG_TYPE)
    if log is not None:
        write_whole(log, render_template(LOG_TEMPLATE_NAME))
    tasks = local_path_of(folder, settings.records, TASKS_TYPE)
    if tasks is not None:
        write_whole(tasks / README_NAME, render_task_list([], settings.statuses))


def register_profile(folder: Path, engine_root: str, environ: Mapping[str, str]) -> List[str]:
    """Add the atlas's profile to the engine's known profiles, and give the lines to show."""
    try:
        machine = this_machine(environ, platform.system())
    except ValueError as error:
        raise Refusal(str(error)) from error
    ready = ready_profile(str(project_profile_folder_of(folder)), engine_root=Path(engine_root), machine=machine)
    if ready.problem:
        raise Refusal(ready.problem)
    return ready.lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def create_atlas(request: CreateRequest, settings: Settings, places: ScriptProfile, environ: Mapping[str, str]) -> "tuple[Path, List[str]]":
    """Create the atlas, add its profile to the known profiles, and give its folder and the lines to show. Nothing is left of it when writing fails."""
    parent = Path(request.parent).expanduser().resolve()
    folder = parent / request.name
    check_name(request.name, folder, places.engine_root)
    parent.mkdir(parents=True, exist_ok=True)
    problem = folder_problem(folder)
    if problem:
        raise Refusal(problem)
    project = request.project or settings.project or request.name
    existed = folder.exists()
    try:
        write_profile(folder, request.name, project, settings.module_folder, places.engine_root)
        if request.with_module:
            write_own_module(folder, request.name, places.engine_root)
        write_records(folder, settings, request.name, project)
    except (OSError, ValueError, Refusal) as error:
        remove_written(folder, existed)
        raise Refusal(f"cannot create the atlas: {error}") from error
    return folder, register_profile(folder, places.engine_root, environ)
