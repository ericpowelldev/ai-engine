"""Gather the content of every loaded module by content-type: the module listed last that declares a type handles it, and its validator reads the items of every loaded module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping

from baseline.content.entry import Entry, entry_source
from baseline.content.route import routing_problem
from baseline.content.validator import load_validator, run_validator
from baseline.issues.issues import Issues
from baseline.profiles.resolve import LoadedModule

# TYPES ---------------------------------------------------------------- #


@dataclass
class ContentType:
    """One handled content-type: the module that handles it, its declaration, the entries gathered for it in load order, and each entry that a later entry of the same name replaced, in the order replaced."""

    name: str
    handler: str
    handler_folder: Path
    path: str
    validator: str
    on_demand: bool
    entries: Dict[str, Entry] = field(default_factory=dict)
    replaced: List[Entry] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

# The option of a handling module whose object of limits its validator receives.
LIMITS_OPTION = "limits"

# HELPERS ---------------------------------------------------------------- #


def _limits_of(module_settings: Mapping[str, Any]) -> dict:
    """Give a copy of the option `limits` in a module's resolved settings, empty when it is missing or no object."""
    found = module_settings.get(LIMITS_OPTION)
    return copy.deepcopy(found) if isinstance(found, dict) else {}


def content_items(module: LoadedModule, content_type: ContentType) -> List[Path]:
    """List the items inside the content-type's path in a module, in name order: a path that names a file is its one item."""
    place = Path(module.folder) / content_type.path
    if place.is_file():
        return [place]
    if not place.is_dir():
        return []
    return sorted((item for item in place.iterdir() if not item.name.startswith(".")), key=lambda item: item.name)


def _add_entry(content_type: ContentType, module: LoadedModule, raw: dict, known_brands: List[str], source: str, issues: Issues) -> None:
    """Keep one entry when its routing fields are valid, an entry of the same name moving to the place of the replacing module and joining the content-type's replaced entries."""
    problem = routing_problem(raw["fields"], known_brands)
    if problem:
        issues.add(f"{source} {raw['name']}", problem)
        return
    earlier = content_type.entries.pop(raw["name"], None)
    if earlier is not None:
        content_type.replaced.append(earlier)
    content_type.entries[raw["name"]] = Entry(raw["name"], module.key, raw["fields"])


def _fill_content_type(content_type: ContentType, modules: List[LoadedModule], limits: dict, known_brands: List[str], issues: Issues) -> None:
    """Run the handler's validator on the items of every module in load order, keeping the valid entries."""
    function, problem = load_validator(Path(content_type.handler_folder) / content_type.validator)
    if function is None:
        issues.add(f"{issues.module_source(content_type.handler)} {content_type.name}", problem)
        return
    for module in modules:
        for item in content_items(module, content_type):
            source = entry_source(issues.module_source(module.key), content_type.name, item.name)
            raw_entries, problems = run_validator(function, item, limits)
            for found in problems:
                issues.add(source, found)
            for raw in raw_entries:
                _add_entry(content_type, module, raw, known_brands, source, issues)


# CORE - CONTENT GATHERING ---------------------------------------------------------------- #


def handled_content_types(modules: Iterable[LoadedModule]) -> Dict[str, ContentType]:
    """Work out, from every declaration, the module that handles each content-type: the one listed last that declares it."""
    handled: Dict[str, ContentType] = {}
    for module in modules:
        for declaration in module.declaration.content_types:
            handled.pop(declaration["name"], None)
            handled[declaration["name"]] = ContentType(
                name=declaration["name"],
                handler=module.key,
                handler_folder=Path(module.folder),
                path=declaration["path"],
                validator=declaration["validator"],
                on_demand=declaration.get("on_demand", False),
            )
    return handled


def handler_limits(modules: Iterable[LoadedModule]) -> Callable[[str], dict]:
    """Give a reader of the limits of each content-type: a copy of the option `limits` in the resolved settings of the module that handles it, empty when it is missing or no object."""
    loaded = list(modules)
    settings = {module.key: module.settings for module in loaded}
    handlers = {name: content_type.handler for name, content_type in handled_content_types(loaded).items()}

    def limits(name: str) -> dict:
        """Give the limits of one content-type."""
        return _limits_of(settings.get(handlers.get(name, ""), {}))

    return limits


def gather_content(modules: Iterable[LoadedModule], known_brands: Iterable[str], issues: Issues) -> Dict[str, ContentType]:
    """Gather the entries of every handled content-type from the loaded modules in load order, each validator receiving the limits in the settings of its content-type's handler. Content of a type that no loaded module handles is passed over."""
    loaded = list(modules)
    brands = list(known_brands)
    content_types = handled_content_types(loaded)
    for content_type in content_types.values():
        module_settings = next((module.settings for module in loaded if module.key == content_type.handler), {})
        _fill_content_type(content_type, loaded, _limits_of(module_settings), brands, issues)
    return content_types
