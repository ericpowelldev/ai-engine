"""Gather the content of every loaded module by content-type: the module listed last that declares a type handles it, and its validator reads the items of every loaded module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Callable, Dict, Iterable, List, Mapping, Optional

from baseline.content.entry import Entry, entry_source
from baseline.content.route import routing_problem
from baseline.content.validator import load_validator, run_validator
from baseline.issues.issues import Issues
from baseline.profiles.resolve import LoadedModule

# TYPES ---------------------------------------------------------------- #


@dataclass
class ContentType:
    """One handled content-type: the module that handles it, its declaration, and the entries gathered for it in load order."""

    name: str
    handler: str
    handler_folder: Path
    path: str
    validator: str
    on_demand: bool
    entries: Dict[str, Entry] = field(default_factory=dict)


# CONSTANTS ---------------------------------------------------------------- #

CONTENT_FOLDER_NAME = "content"

# The option of a handling module whose object of limits its validator receives.
LIMITS_OPTION = "limits"

# HELPERS ---------------------------------------------------------------- #


def _posix(relative: str) -> PurePosixPath:
    """Read a relative path written with either kind of slash."""
    return PurePosixPath(relative.replace("\\", "/"))


def _items(module: LoadedModule, content_type: ContentType) -> List[Path]:
    """List the items inside the content-type's path in a module, in name order: a path that names a file is its one item."""
    place = Path(module.folder) / content_type.path
    if place.is_file():
        return [place]
    if not place.is_dir():
        return []
    return sorted((item for item in place.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def _content_folders(module: LoadedModule) -> List[str]:
    """List the names of the folders inside a module's `content/` folder, hidden ones left out."""
    root = Path(module.folder) / CONTENT_FOLDER_NAME
    if not root.is_dir():
        return []
    return sorted(item.name for item in root.iterdir() if item.is_dir() and not item.name.startswith("."))


def _add_entry(content_type: ContentType, module: LoadedModule, raw: dict, known_brands: List[str], source: str, issues: Issues) -> None:
    """Keep one entry when its routing fields are valid, an entry of the same name moving to the place of the replacing module."""
    problem = routing_problem(raw["fields"], known_brands)
    if problem:
        issues.add(f"{source} {raw['name']}", problem)
        return
    content_type.entries.pop(raw["name"], None)
    content_type.entries[raw["name"]] = Entry(raw["name"], module.name, raw["fields"])


def _fill_content_type(content_type: ContentType, modules: List[LoadedModule], limits: dict, known_brands: List[str], issues: Issues) -> None:
    """Run the handler's validator on the items of every module in load order, keeping the valid entries."""
    function, problem = load_validator(Path(content_type.handler_folder) / content_type.validator)
    if function is None:
        issues.add(f"module {content_type.handler} {content_type.name}", problem)
        return
    for module in modules:
        for item in _items(module, content_type):
            source = entry_source(module.name, content_type.name, item.name)
            raw_entries, problems = run_validator(function, item, limits)
            for found in problems:
                issues.add(source, found)
            for raw in raw_entries:
                _add_entry(content_type, module, raw, known_brands, source, issues)


def _report_unhandled(modules: List[LoadedModule], content_types: Mapping[str, ContentType], issues: Issues) -> None:
    """Warn once per content-type that loaded modules bring in `content/<content-type>/` and no loaded module handles."""
    handled_paths = {_posix(content_type.path) for content_type in content_types.values()}
    bringers: Dict[str, List[str]] = {}
    for module in modules:
        for name in _content_folders(module):
            if name not in content_types and PurePosixPath(CONTENT_FOLDER_NAME, name) not in handled_paths:
                bringers.setdefault(name, []).append(module.name)
    for name, names in bringers.items():
        issues.add(f"content-type {name}", f"no loaded module handles it, so the content of {', '.join(names)} is ignored")


# CORE - CONTENT GATHERING ---------------------------------------------------------------- #


def handled_content_types(modules: Iterable[LoadedModule]) -> Dict[str, ContentType]:
    """Work out, from every declaration, the module that handles each content-type: the one listed last that declares it."""
    handled: Dict[str, ContentType] = {}
    for module in modules:
        for declaration in module.declaration.content_types:
            handled.pop(declaration["name"], None)
            handled[declaration["name"]] = ContentType(
                name=declaration["name"],
                handler=module.name,
                handler_folder=Path(module.folder),
                path=declaration["path"],
                validator=declaration["validator"],
                on_demand=declaration.get("on_demand", False),
            )
    return handled


def handler_limits(modules: Iterable[LoadedModule]) -> Callable[[str], dict]:
    """Give a reader of the limits of each content-type: a copy of the option `limits` in the resolved settings of the module that handles it, empty when it is missing or no object."""
    loaded = list(modules)
    settings = {module.name: module.settings for module in loaded}
    handlers = {name: content_type.handler for name, content_type in handled_content_types(loaded).items()}

    def limits(name: str) -> dict:
        """Give the limits of one content-type."""
        found = settings.get(handlers.get(name, ""), {}).get(LIMITS_OPTION)
        return copy.deepcopy(found) if isinstance(found, dict) else {}

    return limits


def gather_content(
    modules: Iterable[LoadedModule],
    known_brands: Iterable[str],
    issues: Issues,
    limits: Optional[Callable[[str], dict]] = None,
) -> Dict[str, ContentType]:
    """Gather the entries of every handled content-type from the loaded modules in load order, each validator receiving the limits that `limits` gives for its content-type, and warn about content that no module handles."""
    loaded = list(modules)
    brands = list(known_brands)
    content_types = handled_content_types(loaded)
    for content_type in content_types.values():
        found = limits(content_type.name) if limits else None
        _fill_content_type(content_type, loaded, dict(found) if isinstance(found, Mapping) else {}, brands, issues)
    _report_unhandled(loaded, content_types, issues)
    return content_types
