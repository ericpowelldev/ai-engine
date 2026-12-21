"""Load the wiring of each loaded module for one brand: its `wiring/shared/` and `wiring/<brand>/` connectors files, each under the module's own namespace, with their lists of connectors per phase, amendments, and content steps."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import os
import re
import sys
import types
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from baseline.issues.issues import Issues
from lib.names.names import is_valid_path_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Connector:
    """One connector function: its name, the wiring folder it comes from (`shared` or the brand), and the function, which receives the context."""

    name: str
    folder: str
    function: Callable


@dataclass
class ModuleWiring:
    """One loaded module's wiring for a brand: its connectors per phase, its amendments as (part, function), its content steps as (stage, function), the connectors files that loaded, and those that failed to load."""

    name: str
    folder: str
    connectors: Dict[str, List[Connector]] = field(default_factory=dict)
    amendments: List[Tuple[str, Callable]] = field(default_factory=list)
    content_steps: List[Tuple[str, Callable]] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    failed_files: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

WIRING_FOLDER_NAME = "wiring"
SHARED_FOLDER_NAME = "shared"
CONNECTORS_MODULE_NAME = "connectors"

# The namespace that every loaded wiring lives under, as `<root>.<key>.<folder>.connectors`.
NAMESPACE_ROOT = "engine_module_wiring"

PHASE_HAND = "hand"
PHASE_READ = "read"
PHASE_WRITE = "write"
PHASE_LAST = "last"

# The four phases in the order a wiring runs them.
PHASES = (PHASE_HAND, PHASE_READ, PHASE_WRITE, PHASE_LAST)

AMENDMENTS_LIST_NAME = "AMENDMENTS"
CONTENT_STEPS_LIST_NAME = "CONTENT_STEPS"

NOT_A_KEY_PATTERN = re.compile(r"[^A-Za-z0-9_]")

# HELPERS ---------------------------------------------------------------- #


def phase_list_name(phase: str) -> str:
    """Give the name of the list that holds a phase's connectors in a connectors file."""
    return phase.upper()


def _purge(namespace: str) -> None:
    """Forget a namespace and everything loaded under it, so that a load starts clean."""
    for name in [name for name in sys.modules if name == namespace or name.startswith(namespace + ".")]:
        del sys.modules[name]


def _namespace_package(name: str, folders: List[str]) -> None:
    """Create and register a package that has no file, searching the given folders."""
    package = types.ModuleType(name)
    package.__path__ = folders  # type: ignore[attr-defined]
    sys.modules[name] = package


def _module_key(position: int, name: str) -> str:
    """Give a module's unique package name: its position in the load order and its entry's name, made safe for an import."""
    return f"m{position}_{NOT_A_KEY_PATTERN.sub('_', name)}"


def _stated_list(source_module: object, list_name: str, source: str, issues: Issues) -> list:
    """Read a list that a connectors file states: empty when it is missing, and empty with an issue when it is no list."""
    value = getattr(source_module, list_name, None)
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        issues.add(source, f"{list_name} is not a list, so it is ignored")
        return []
    return list(value)


def _connector_list(source_module: object, phase: str, folder: str, source: str, issues: Issues) -> List[Connector]:
    """Read a phase's connectors, keeping each function and reporting each other item."""
    list_name = phase_list_name(phase)
    found: List[Connector] = []
    for item in _stated_list(source_module, list_name, source, issues):
        if callable(item):
            found.append(Connector(str(getattr(item, "__name__", type(item).__name__)), folder, item))
        else:
            issues.add(source, f"an item of {list_name} is not a function, so it is skipped")
    return found


def _pair_list(source_module: object, list_name: str, source: str, issues: Issues) -> List[Tuple[str, Callable]]:
    """Read a list of pairs of a text and a function, reporting each other item."""
    found: List[Tuple[str, Callable]] = []
    for item in _stated_list(source_module, list_name, source, issues):
        valid = isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], str) and callable(item[1])
        if valid:
            found.append((item[0], item[1]))
        else:
            issues.add(source, f"an item of {list_name} is not a pair of a text and a function, so it is skipped")
    return found


def brand_problem(brand: str) -> Optional[str]:
    """Say why a brand cannot be wired, or give None."""
    if brand == SHARED_FOLDER_NAME:
        return f"{SHARED_FOLDER_NAME} is the folder of every brand's wiring, never a brand"
    if not is_valid_path_name(brand):
        return f"the brand {brand!r} is not a name of lowercase letters, digits, and dashes"
    return None


# CORE - WIRING LOAD ---------------------------------------------------------------- #


def connectors_file_of(module_folder: str, folder: str) -> str:
    """Give the path of a module's connectors file in one wiring folder (`shared` or a brand)."""
    return os.path.join(module_folder, WIRING_FOLDER_NAME, folder, f"{CONNECTORS_MODULE_NAME}.py")


def load_connectors_file(module_folder: str, key: str, folder: str) -> object:
    """Import a connectors file as `<root>.<key>.<folder>.connectors`, the module's `wiring/` folder being the package `<root>.<key>`, so that its siblings and `..shared` can be imported relatively."""
    package = f"{NAMESPACE_ROOT}.{key}"
    if package not in sys.modules:
        _namespace_package(package, [os.path.join(module_folder, WIRING_FOLDER_NAME)])
    importlib.invalidate_caches()
    return importlib.import_module(f"{package}.{folder}.{CONNECTORS_MODULE_NAME}")


def _read_file(wiring: ModuleWiring, key: str, folder: str, issues: Issues) -> None:
    """Load one connectors file of a module into its wiring, or report why it failed. A missing file is no issue."""
    path = connectors_file_of(wiring.folder, folder)
    if not os.path.isfile(path):
        return
    source = f"module {wiring.name}, {path}"
    try:
        loaded = load_connectors_file(wiring.folder, key, folder)
    except Exception as error:  # a connectors file is a module's code, and any failure is reported
        issues.add(source, f"the connectors file failed to load: {type(error).__name__}: {error}")
        wiring.failed_files.append(path)
        return
    wiring.files.append(path)
    for phase in PHASES:
        wiring.connectors[phase].extend(_connector_list(loaded, phase, folder, source, issues))
    wiring.amendments.extend(_pair_list(loaded, AMENDMENTS_LIST_NAME, source, issues))
    wiring.content_steps.extend(_pair_list(loaded, CONTENT_STEPS_LIST_NAME, source, issues))


def load_wiring(modules: Sequence, brand: str, issues: Issues) -> List[ModuleWiring]:
    """Load, for a brand, each module's `wiring/shared/` file and then its `wiring/<brand>/` file, in load order. Each module has a `name` (its entry's name) and a `folder`. A brand that cannot be one loads nothing, with an issue."""
    problem = brand_problem(brand)
    if problem is not None:
        issues.add(f"brand {brand}", problem)
        return []
    _purge(NAMESPACE_ROOT)
    _namespace_package(NAMESPACE_ROOT, [])
    loaded: List[ModuleWiring] = []
    for position, module in enumerate(modules):
        wiring = ModuleWiring(name=module.name, folder=str(module.folder), connectors={phase: [] for phase in PHASES})
        key = _module_key(position, module.name)
        for folder in (SHARED_FOLDER_NAME, brand):
            _read_file(wiring, key, folder, issues)
        loaded.append(wiring)
    return loaded


def stated_amendments(wirings: Sequence[ModuleWiring]) -> List[Tuple[str, Callable, str]]:
    """List every module's amendments in load order as (part, function, entry name)."""
    return [(part, function, wiring.name) for wiring in wirings for part, function in wiring.amendments]


def stated_content_steps(wirings: Sequence[ModuleWiring]) -> List[Tuple[str, str, Callable]]:
    """List every module's content steps in load order as (entry name, stage, function), the form that ordering the steps reads."""
    return [(wiring.name, stage, function) for wiring in wirings for stage, function in wiring.content_steps]
