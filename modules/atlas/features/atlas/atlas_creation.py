"""Creating an atlas in the folder the architect names: its profile, a module of its own only when one is wanted, its entry documents, its handoff, its log, and the places of its local records, with its profile added to the engine's known profiles."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from string import Template
from typing import Dict, List, Mapping

from baseline.features.creating.module import create_module, folder_problem, remove_written
from baseline.features.creating.profile import create_project_profile
from baseline.file_names import PROJECT_MODULE_FOLDER_NAME
from baseline.features.launching.machine import this_machine
from baseline.features.launching.ready import ready_profile
from baseline.features.profiles.profile_file import path_text
from baseline.features.entry.script_session import ScriptProfile
from lib.files.files import write_whole

from .atlas_map import HANDOFF_TYPE, LOG_TYPE, STORE_LOCAL, TASKS_TYPE, local_path_of
from .atlas_settings import Refusal, Settings, project_profile_folder_of
from .atlas_tasks import TASK_BOARD_NAME, render_task_board

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class CreateRequest:
    """What the architect gives a new atlas: its own folder, its name, the project it tracks, and whether it gets a module of its own."""

    folder: str
    name: str
    project: str
    with_module: bool


# CONSTANTS ---------------------------------------------------------------- #

TEMPLATE_FOLDER = Path(__file__).resolve().parent / "template"
README_NAME = "README.md"
ENTRY_DOCUMENT_NAME = "AGENTS.md"
ROOT_TEMPLATE_NAMES = (README_NAME, ENTRY_DOCUMENT_NAME)
# The types of record whose place is one file, each with the template that the file starts from.
FILE_TEMPLATE_NAMES = {HANDOFF_TYPE: "HANDOFF.md", LOG_TYPE: "log.md"}
# The short name by which an atlas's profile names this module.
MODULE_NAME = "engine-atlas"

# What goes in the place of each type of record, for the table of places in an atlas's README.
RECORD_MEANINGS = {
    HANDOFF_TYPE: "Where the work stands now, and what comes next",
    "research": "The project's own research, one topic per document",
    "references": "Material from outside the project",
    "blueprints": "What to build, and how it should work",
    TASKS_TYPE: "The tasks, one numbered folder each, and the generated task board",
    "plans": "The plans, beside the tasks",
    LOG_TYPE: "The log: decisions and findings",
    "notes": "Freeform notes, in no set form",
    "assets": "Everything else that the project makes, such as mockups, scripts, and deliverables",
}

# HELPERS ---------------------------------------------------------------- #


def render_template(file_name: str, **values: str) -> str:
    """Fill a file of the template folder with values."""
    return Template((TEMPLATE_FOLDER / file_name).read_text(encoding="utf-8")).safe_substitute(values)


def table_cell(value: object) -> str:
    """Give a value as the text of one cell of a markdown table."""
    return " ".join(str(value).splitlines()).replace("|", "\\|")


def render_places(records: Dict[str, dict]) -> str:
    """Render the table that says where each type of record goes, by the map."""
    lines = ["| Record | Place | What goes there |", "|---|---|---|"]
    for name, entry in records.items():
        if entry.get("store") == STORE_LOCAL:
            place, content = f"`{entry.get('path')}`", RECORD_MEANINGS.get(name, "")
        else:
            place, content = entry.get("where"), entry.get("form")
        lines.append(f"| {name} | {table_cell(place)} | {table_cell(content)} |")
    return "\n".join(lines)


def write_profile(folder: Path, name: str, project: str, module_folder: str, engine_root: str) -> None:
    """Write the atlas's profile: its name and description, this module's name and path, and the configuration of it that names the project."""
    modules = {MODULE_NAME: path_text(module_folder, str(project_profile_folder_of(folder)), engine_root)}
    configuration = {MODULE_NAME: {"options": {"project": project}}}
    create_project_profile(folder, name, f"The atlas of the project {project}.", modules=modules, configuration=configuration)


def write_own_module(folder: Path, name: str, engine_root: str, home_folder: str) -> None:
    """Create the atlas's own module from the engine's template, introduced in the load order of the atlas's profile."""
    created = create_module(str(folder / PROJECT_MODULE_FOLDER_NAME), name, str(project_profile_folder_of(folder)), engine_root, home_folder=home_folder)
    if created.problems:
        raise Refusal("; ".join(created.problems))


def write_records(folder: Path, settings: Settings, project: str) -> None:
    """Write the entry documents, the place of each local record, a file or a folder, and the generated task board."""
    places = render_places(settings.records)
    for file_name in ROOT_TEMPLATE_NAMES:
        write_whole(folder / file_name, render_template(file_name, project=project, places=places))
    for type_name in settings.records:
        path = local_path_of(folder, settings.records, type_name)
        if path is None:
            continue
        if type_name in FILE_TEMPLATE_NAMES:
            write_whole(path, render_template(FILE_TEMPLATE_NAMES[type_name]))
        else:
            path.mkdir(parents=True, exist_ok=True)
    tasks = local_path_of(folder, settings.records, TASKS_TYPE)
    if tasks is not None:
        write_whole(tasks / TASK_BOARD_NAME, render_task_board([], settings.statuses))


def register_profile(folder: Path, engine_root: str, environ: Mapping[str, str]) -> List[str]:
    """Add the atlas's profile to the engine's known profiles, and give the lines to show."""
    try:
        machine = this_machine(environ)
    except ValueError as error:
        raise Refusal(str(error)) from error
    ready = ready_profile(str(project_profile_folder_of(folder)), engine_root=Path(engine_root), machine=machine, environ=environ)
    if ready.problem:
        raise Refusal(ready.problem)
    return ready.lines


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def create_atlas(request: CreateRequest, settings: Settings, places: ScriptProfile, environ: Mapping[str, str]) -> "tuple[Path, List[str]]":
    """Create the atlas in the folder that the request names, which is new or empty, add its profile to the known profiles, and give its folder and the lines to show. Nothing is left of it when writing fails."""
    name = request.name.strip()
    project = request.project.strip()
    if not name:
        raise Refusal("the name is empty: --name gives the atlas's name")
    if not project:
        raise Refusal("the project is empty: --project names the project that the atlas tracks")
    folder = Path(request.folder).expanduser().resolve()
    problem = folder_problem(folder)
    if problem:
        raise Refusal(problem)
    existed = folder.exists()
    try:
        write_profile(folder, name, project, settings.module_folder, places.engine_root)
        if request.with_module:
            write_own_module(folder, name, places.engine_root, places.home_folder)
        write_records(folder, settings, project)
    except (OSError, ValueError, Refusal) as error:
        remove_written(folder, existed)
        raise Refusal(f"cannot create the atlas: {error}") from error
    return folder, register_profile(folder, places.engine_root, environ)
