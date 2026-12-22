"""Gather the content of every loaded module by content-type: the module listed last that declares a type handles it, and its validator reads the items of every loaded module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional

from baseline.features.amendments.validate import AMENDMENTS_TYPE
from baseline.features.content.entry import Entry, entry_source
from baseline.features.content.item_feature import is_item_on
from baseline.features.content.route import routing_problem
from baseline.features.content.validator import load_validator, run_validator
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import FEATURE_KEY, ON_DEMAND_KEY
from baseline.features.profiles.resolve import LoadedModule
from lib.documents.item import SKILLS_FIELD, visible_items
from lib.options.caps import CUT_PERCENT_KEY
from lib.options.headroom import HEADROOM_PERCENT_TEXT, is_headroom_percent
from lib.options.settings_file import OptionCheck, check_options

# TYPES ---------------------------------------------------------------- #


@dataclass
class ContentType:
    """One handled content-type: the module that handles it, its declaration, the entries gathered for it in load order, each entry that a later entry of the same name replaced, in the order replaced, and whether its entries are loaded on demand."""

    name: str
    handler: str
    handler_folder: Path
    path: str
    validator: str
    entries: Dict[str, Entry] = field(default_factory=dict)
    replaced: List[Entry] = field(default_factory=list)
    on_demand: bool = False


# CONSTANTS ---------------------------------------------------------------- #

# The option of a handling module that holds an object of limits for each content-type it handles, as `limits.<content-type>`.
LIMITS_OPTION = "limits"
# The group of the baseline's options that holds the settings of the caps.
CAPS_OPTION = "caps"

cap_checks = {CUT_PERCENT_KEY: OptionCheck(is_headroom_percent, HEADROOM_PERCENT_TEXT)}

# HELPERS ---------------------------------------------------------------- #


def _limits_of(module_settings: Mapping[str, Any], content_type: str, cut_percent: Optional[int]) -> dict:
    """Give a copy of the limits of one content-type in its handler's resolved settings, empty when they are missing or no object, with the cut percentage when there is one."""
    by_type = module_settings.get(LIMITS_OPTION)
    found = by_type.get(content_type) if isinstance(by_type, dict) else None
    limits = copy.deepcopy(found) if isinstance(found, dict) else {}
    if cut_percent is not None:
        limits[CUT_PERCENT_KEY] = cut_percent
    return limits


def content_items(module: LoadedModule, content_type: ContentType) -> List[Path]:
    """List the items inside the content-type's path in a module, in name order: a path that names a file is its one item. A folder of amendments only groups them, so each file in it is an item."""
    place = Path(module.folder) / content_type.path
    if place.is_file():
        return [place]
    if not place.is_dir():
        return []
    items = visible_items(place)
    if content_type.name == AMENDMENTS_TYPE:
        return [file for item in items for file in (visible_items(item) if item.is_dir() else [item])]
    return items


def _item_name(module: LoadedModule, content_type: ContentType, item: Path) -> str:
    """Give the path of an item inside the content-type's path, or the file's name when that path is the item itself."""
    place = Path(module.folder) / content_type.path
    return item.name if item == place else item.relative_to(place).as_posix()


def _add_entry(content_type: ContentType, module: LoadedModule, item: Path, raw: dict, known_brands: List[str], source: str, issues: Issues) -> None:
    """Keep one entry of an item when its routing fields are valid, an entry of the same name moving to the place of the replacing module and joining the content-type's replaced entries."""
    problem = routing_problem(raw["fields"], known_brands)
    if problem:
        issues.add(f"{source} {raw['name']}", problem)
        return
    earlier = content_type.entries.pop(raw["name"], None)
    if earlier is not None:
        content_type.replaced.append(earlier)
    content_type.entries[raw["name"]] = Entry(raw["name"], module.key, raw["fields"], str(item) if item.is_dir() else None)


def _usable_skills(raw: dict, module: LoadedModule, item: Path, known_brands: List[str], source: str, issues: Issues) -> dict:
    """Give an entry without each of its item's skills whose folder states a feature that is off, or whose routing fields are not valid."""
    skills = raw["fields"].get(SKILLS_FIELD)
    if not isinstance(skills, dict):
        return raw
    kept = {}
    for name, skill in skills.items():
        skill_source = f"{source} {SKILLS_FIELD}/{name}"
        if not is_item_on(item / SKILLS_FIELD / name, module.features, skill_source, issues):
            continue
        problem = routing_problem(skill, known_brands)
        if problem:
            issues.add(skill_source, problem)
        else:
            kept[name] = skill
    return {**raw, "fields": {**raw["fields"], SKILLS_FIELD: kept}}


def _fill_content_type(content_type: ContentType, modules: List[LoadedModule], limits: dict, known_brands: List[str], issues: Issues) -> None:
    """Run the handler's validator on the items of every module in load order, leaving out the items of a feature that is off, and keep the valid entries."""
    function, problem = load_validator(Path(content_type.handler_folder) / content_type.validator)
    if function is None:
        issues.add(f"{issues.module_source(content_type.handler)} {content_type.name}", problem)
        return
    for module in modules:
        for item in content_items(module, content_type):
            source = entry_source(issues.module_source(module.key), content_type.name, _item_name(module, content_type, item))
            if not is_item_on(item, module.features, source, issues):
                continue
            raw_entries, problems = run_validator(function, item, limits)
            for found in problems:
                issues.add(source, found)
            for raw in raw_entries:
                _add_entry(content_type, module, item, _usable_skills(raw, module, item, known_brands, source, issues), known_brands, source, issues)


# CORE - CONTENT GATHERING ---------------------------------------------------------------- #


def handled_content_types(modules: Iterable[LoadedModule], issues: Optional[Issues] = None) -> Dict[str, ContentType]:
    """Work out, from every declaration, the module that handles each content-type: the one listed last that declares it. A type of a feature that is off is not declared. Only the baseline handles the amendments: another module's declaration of them is ignored, and is an issue when `issues` is given."""
    handled: Dict[str, ContentType] = {}
    for module in modules:
        for declaration in module.declaration.content_types:
            if FEATURE_KEY in declaration and not module.features[declaration[FEATURE_KEY]]:
                continue
            if declaration["name"] == AMENDMENTS_TYPE and not module.entry.is_baseline:
                if issues is not None:
                    issues.add(issues.module_source(module.key), f"only the baseline handles the content-type {AMENDMENTS_TYPE}, so the declaration is ignored")
                continue
            handled.pop(declaration["name"], None)
            handled[declaration["name"]] = ContentType(
                name=declaration["name"],
                handler=module.key,
                handler_folder=Path(module.folder),
                path=declaration["path"],
                validator=declaration["validator"],
                on_demand=declaration.get(ON_DEMAND_KEY, False),
            )
    return handled


def cut_percent_of(modules: Iterable[LoadedModule], issues: Optional[Issues] = None) -> Optional[int]:
    """Give the checked `caps.cut_percent` of the baseline, or None when no loaded baseline states a default. An unusable value takes the default, and is an issue when `issues` is given."""
    baseline = next((module for module in modules if module.entry.is_baseline), None)
    defaults = baseline.declaration.default_settings.get(CAPS_OPTION) if baseline is not None else None
    if not isinstance(defaults, dict):
        return None
    stated = baseline.settings.get(CAPS_OPTION)
    checked = check_options(stated if isinstance(stated, dict) else {}, cap_checks, defaults, CAPS_OPTION)
    if issues is not None:
        for problem in checked.problems:
            issues.add(issues.module_source(baseline.key), problem)
    return checked.values[CUT_PERCENT_KEY]


def handler_limits(modules: Iterable[LoadedModule]) -> Callable[[str], dict]:
    """Give a reader of the limits of each content-type: a copy of its own object in the option `limits` of the module that handles it, empty when it is missing or no object, with the cut percentage."""
    loaded = list(modules)
    cut_percent = cut_percent_of(loaded)
    settings = {module.key: module.settings for module in loaded}
    handlers = {name: content_type.handler for name, content_type in handled_content_types(loaded).items()}

    def limits(name: str) -> dict:
        """Give the limits of one content-type."""
        return _limits_of(settings.get(handlers.get(name, ""), {}), name, cut_percent)

    return limits


def gather_content(modules: Iterable[LoadedModule], known_brands: Iterable[str], issues: Issues) -> Dict[str, ContentType]:
    """Gather the entries of every handled content-type from the loaded modules in load order, each validator receiving the limits of its own content-type in the settings of the handler. Content of a type that no loaded module handles is passed over."""
    loaded = list(modules)
    brands = list(known_brands)
    content_types = handled_content_types(loaded, issues)
    cut_percent = cut_percent_of(loaded, issues)
    for content_type in content_types.values():
        module_settings = next((module.settings for module in loaded if module.key == content_type.handler), {})
        _fill_content_type(content_type, loaded, _limits_of(module_settings, content_type.name, cut_percent), brands, issues)
    return content_types
