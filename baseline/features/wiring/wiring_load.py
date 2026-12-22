"""Load the wiring of each loaded module for one brand: for each feature that is on, `features/<feature>/wiring/shared/connectors.py` and then `features/<feature>/wiring/<brand>/connectors.py`, with their lists of connectors per phase, amendments, and content steps. A connectors file imports other code of its module by relative imports (`baseline/features/modules/module_code.py`)."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from baseline.features.content.steps import STAGE_FILL, STAGES, ContentStep
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.features.modules.module_code import forget_module_code, import_module_file
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Connector:
    """One connector function: its name, `<feature>.<function>`, and the function, which receives the context."""

    name: str
    function: Callable


@dataclass
class ModuleWiring:
    """One loaded module's wiring for a brand: its connectors per phase, its amendments as (part, function), its content steps, each named as a connector is and with its stage, the connectors files that loaded, and those that failed to load. It is named by its module key."""

    key: str
    folder: str
    connectors: Dict[str, List[Connector]] = field(default_factory=dict)
    amendments: List[Tuple[str, Callable]] = field(default_factory=list)
    content_steps: List[ContentStep] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    failed_files: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

WIRING_FOLDER_NAME = "wiring"
SHARED_FOLDER_NAME = "shared"
CONNECTORS_FILE_NAME = "connectors.py"

PHASE_HAND = "hand"
PHASE_READ = "read"
PHASE_WRITE = "write"
PHASE_LAST = "last"
PHASE_MEASURE = "measure"

# The five phases in the order a wiring runs them.
PHASES = (PHASE_HAND, PHASE_READ, PHASE_WRITE, PHASE_LAST, PHASE_MEASURE)

AMENDMENTS_LIST_NAME = "AMENDMENTS"
CONTENT_STEPS_LIST_NAME = "CONTENT_STEPS"

# HELPERS ---------------------------------------------------------------- #


def features_on(module: object) -> List[str]:
    """List the features of a module that are on, in the order the module lists them."""
    return [name for name, on in module.features.items() if on]


def phase_list_name(phase: str) -> str:
    """Give the name of the list that holds a phase's connectors in a connectors file."""
    return phase.upper()


def _stated_list(source_module: object, list_name: str, source: str, issues: Issues) -> list:
    """Read a list that a connectors file states: empty when it is missing, and empty with an issue when it is no list."""
    value = getattr(source_module, list_name, None)
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        issues.add(source, f"{list_name} is not a list, so it is ignored")
        return []
    return list(value)


def _function_name(feature: str, function: Callable) -> str:
    """Name a function of a connectors file, `<feature>.<function>`."""
    return f"{feature}.{getattr(function, '__name__', type(function).__name__)}"


def _function_list(source_module: object, list_name: str, feature: str, source: str, issues: Issues) -> List[Connector]:
    """Read a list of functions, reporting each other item."""
    found: List[Connector] = []
    for item in _stated_list(source_module, list_name, source, issues):
        if callable(item):
            found.append(Connector(_function_name(feature, item), item))
        else:
            issues.add(source, f"an item of {list_name} is not a function, so it is skipped")
    return found


def _content_steps(source_module: object, module: str, feature: str, source: str, issues: Issues) -> List[ContentStep]:
    """Read the content steps, each a function, or a pair of a stage and a function, reporting each other item and each unknown stage."""
    found: List[ContentStep] = []
    for item in _stated_list(source_module, CONTENT_STEPS_LIST_NAME, source, issues):
        stage, function = item if isinstance(item, (list, tuple)) and len(item) == 2 else (STAGE_FILL, item)
        if not callable(function):
            issues.add(source, f"an item of {CONTENT_STEPS_LIST_NAME} is neither a function nor a pair of a stage and a function, so it is skipped")
            continue
        name = _function_name(feature, function)
        if stage in STAGES:
            found.append(ContentStep(module, name, function, stage))
        else:
            issues.add(source, f"the content step {name} has the unknown stage {stage!r}, so it is skipped: a stage is one of {', '.join(STAGES)}")
    return found


def _amendment_list(source_module: object, source: str, issues: Issues) -> List[Tuple[str, Callable]]:
    """Read the amendments, a list of pairs of a text and a function, reporting each other item."""
    found: List[Tuple[str, Callable]] = []
    for item in _stated_list(source_module, AMENDMENTS_LIST_NAME, source, issues):
        valid = isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], str) and callable(item[1])
        if valid:
            found.append((item[0], item[1]))
        else:
            issues.add(source, f"an item of {AMENDMENTS_LIST_NAME} is not a pair of a text and a function, so it is skipped")
    return found


def brand_problem(brand: str) -> Optional[str]:
    """Say why a brand cannot be wired, or give None."""
    if brand == SHARED_FOLDER_NAME:
        return f"{SHARED_FOLDER_NAME} is the folder of every brand's wiring, never a brand"
    if not is_valid_path_name(brand):
        return f"the brand {brand!r} is not a name of lowercase letters, digits, and dashes"
    return None


# CORE - WIRING LOAD ---------------------------------------------------------------- #


def connectors_file_of(module_folder: str, feature: str, folder: str) -> str:
    """Give the path of a feature's connectors file in one wiring folder (`shared` or a brand)."""
    return os.path.join(module_folder, FEATURES_FOLDER_NAME, feature, WIRING_FOLDER_NAME, folder, CONNECTORS_FILE_NAME)


def wiring_brands(module_folder: str, features: Iterable[str]) -> List[str]:
    """List the brands that the given features of a module have wiring for: the names of their `wiring/<brand>/` folders, never `shared`, each once."""
    brands: Dict[str, None] = {}
    for feature in features:
        folder = Path(module_folder) / FEATURES_FOLDER_NAME / feature / WIRING_FOLDER_NAME
        for item in sorted(folder.iterdir()) if folder.is_dir() else ():
            if item.is_dir() and brand_problem(item.name) is None:
                brands[item.name] = None
    return list(brands)


def _read_file(wiring: ModuleWiring, feature: str, folder: str, issues: Issues) -> None:
    """Load one connectors file of a feature into its module's wiring, or report why it failed. A missing file is no issue."""
    path = connectors_file_of(wiring.folder, feature, folder)
    if not os.path.isfile(path):
        return
    source = f"{issues.module_source(wiring.key)}, {path}"
    try:
        loaded = import_module_file(path)
    except (Exception, SystemExit) as error:  # a connectors file is a module's code, and any failure is reported
        issues.add(source, f"the connectors file failed to load: {type(error).__name__}: {error}")
        wiring.failed_files.append(path)
        return
    wiring.files.append(path)
    for phase in PHASES:
        wiring.connectors[phase].extend(_function_list(loaded, phase_list_name(phase), feature, source, issues))
    wiring.amendments.extend(_amendment_list(loaded, source, issues))
    wiring.content_steps.extend(_content_steps(loaded, wiring.key, feature, source, issues))


def load_wiring(modules: Sequence, brand: str, issues: Issues) -> List[ModuleWiring]:
    """Load, for a brand, the wiring of each module in load order: each feature that is on, in the order the module lists them, its shared file before its brand's. Each module has a `key`, a `folder`, and `features`, each feature with whether it is on. A brand that cannot be one loads nothing, with an issue."""
    problem = brand_problem(brand)
    if problem is not None:
        issues.add(f"brand {brand}", problem)
        return []
    importlib.invalidate_caches()
    loaded: List[ModuleWiring] = []
    for module in modules:
        forget_module_code(str(module.folder))
        wiring = ModuleWiring(key=module.key, folder=str(module.folder), connectors={phase: [] for phase in PHASES})
        for feature in features_on(module):
            for folder in (SHARED_FOLDER_NAME, brand):
                _read_file(wiring, feature, folder, issues)
        loaded.append(wiring)
    return loaded


def stated_amendments(wirings: Sequence[ModuleWiring]) -> List[Tuple[str, Callable, str]]:
    """List every module's amendments in load order as (part, function, module key)."""
    return [(part, function, wiring.key) for wiring in wirings for part, function in wiring.amendments]


def stated_content_steps(wirings: Sequence[ModuleWiring]) -> List[ContentStep]:
    """List every module's content steps in load order."""
    return [step for wiring in wirings for step in wiring.content_steps]
