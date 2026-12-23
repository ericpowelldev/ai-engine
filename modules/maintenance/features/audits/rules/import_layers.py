"""The audit `import_layers`: each import of Python code that breaks the order of the engine's parts. Code uses the standard library of the oldest Python that runs the engine and no installed package, the library imports only itself, the baseline knows no module, a relative import stays in its part, and no files import each other in a circle."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from collections import deque
from pathlib import Path
from typing import Container, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULES_FOLDER_NAME
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

from .findings import Finding
from .files import TESTS_FOLDER, part_of, relative_name
from .python_code import ImportedName, assigned_expressions, import_base, imported_files, imports_of, is_library_module, last_name, loaded_path_pieces, nodes_of, parse_python

# TYPES ---------------------------------------------------------------- #

# A line of a file, and what is wrong there.
Problem = Tuple[int, str]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "import_layers"

# The file at the engine's root that starts every script, which knows the baseline and no module.
ENTRY_MODULE = Path(ENTRY_SCRIPT_FILE_NAME).stem

# The packages through which code reaches a module: the folder of the engine's own modules, and the package that the baseline registers for each module.
MODULE_PACKAGES = (MODULES_FOLDER_NAME, "engine_modules")
ENGINE_PACKAGES = (BASELINE_FOLDER_NAME, ENTRY_MODULE, LIB_FOLDER_NAME, TESTS_FOLDER)

# The constants of the baseline that hold the name of a folder of the engine.
FOLDER_CONSTANTS = {"BASELINE_FOLDER_NAME": BASELINE_FOLDER_NAME, "MODULES_FOLDER_NAME": MODULES_FOLDER_NAME}

# The parts of the standard library that came after Python 3.9, each with the first version that has it.
NEWER_LIBRARY_MODULES = {"annotationlib": (3, 14), "compression": (3, 14), "profiling": (3, 15), "tomllib": (3, 11)}

INSTALLED_MESSAGE = "imports {name}, which is no part of the standard library"
NEWER_MESSAGE = "imports {name}, which Python {version} does not have"
LIBRARY_MESSAGE = "reaches the baseline, and the library reaches only itself"
MODULES_MESSAGE = "reaches the code of a module, which only the module itself does"
OUTSIDE_MESSAGE = "a relative import leaves {part}"
CIRCLE_MESSAGE = "files import each other in a circle: {files}"

# HELPERS ---------------------------------------------------------------- #


def library_problem(name: str, minimum_version: Tuple[int, ...], is_guarded: bool) -> Optional[str]:
    """Return why the oldest Python that runs the engine cannot import a top-level name, or None. A part of the standard library that is too new is no problem where the code says what happens without it."""
    first_version = NEWER_LIBRARY_MODULES.get(name)
    if first_version is None:
        return None if is_library_module(name) else INSTALLED_MESSAGE.format(name=name)
    if is_guarded or first_version <= tuple(minimum_version):
        return None
    return NEWER_MESSAGE.format(name=name, version=".".join(map(str, minimum_version)))


def loaded_parts(call: ast.AST, assigned: Mapping[str, ast.AST]) -> Set[str]:
    """Give the parts of the engine that the path given to a loader of files names, the baseline or the modules. The folder `modules` of a `features` folder is no such part."""
    found: Set[str] = set()
    before = ""
    for piece in loaded_path_pieces(call, assigned):
        text = piece.value if isinstance(piece, ast.Constant) else FOLDER_CONSTANTS.get(last_name(piece), "")
        for name in text.replace(":", "/").split("/") if isinstance(text, str) else []:
            if name in (BASELINE_FOLDER_NAME, MODULES_FOLDER_NAME) and before != FEATURES_FOLDER_NAME:
                found.add(name)
            before = name or before
    return found

# CORE - ONE IMPORT ---------------------------------------------------------------- #


def relative_import_problem(name: ImportedName, file: Path, boundary: Path) -> Optional[str]:
    """Return what is wrong with a relative import that leaves the folder it belongs to, or None."""
    base = import_base(name, file)
    return None if base == boundary or boundary in base.parents else OUTSIDE_MESSAGE.format(part=boundary.name)


def layer_problem(reached: Container[str], part: str, is_engine: bool) -> Optional[str]:
    """Return what is wrong with code of a part that reaches other parts, or None. What a module reaches of another module is the matter of another audit."""
    if is_engine and any(package in reached for package in MODULE_PACKAGES):
        return MODULES_MESSAGE
    return LIBRARY_MESSAGE if part == LIB_FOLDER_NAME and BASELINE_FOLDER_NAME in reached else None


def file_problems(file: Path, tree: ast.Module, names: Sequence[ImportedName], folder: Path, engine_root: Path, minimum_version: Tuple[int, ...], own_names: Container[str]) -> List[Problem]:
    """List what is wrong with the imports of one file, each problem once, at its first line."""
    is_engine, part = folder == engine_root, part_of(file, engine_root)
    boundary = folder / part if is_engine else folder
    found: List[Tuple[int, Optional[str]]] = []
    for name in names:
        if name.level:
            found.append((name.line, relative_import_problem(name, file, boundary)))
            continue
        top = name.parts[0]
        found.append((name.line, layer_problem((top,), part, is_engine)))
        if top not in ENGINE_PACKAGES and top not in MODULE_PACKAGES and top not in own_names:
            found.append((name.line, library_problem(top, minimum_version, name.is_guarded)))
    # A test loads what it tests by its path, so only the code itself is held to the parts it loads.
    if is_engine and part in (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME) and TESTS_FOLDER not in file.relative_to(engine_root).parts:
        assigned = assigned_expressions(tree)
        found.extend((node.lineno, layer_problem(loaded_parts(node, assigned), part, is_engine)) for node in nodes_of(tree) if isinstance(node, ast.Call))
    first_lines: Dict[str, int] = {}
    for line, problem in sorted((line, problem) for line, problem in found if problem):
        first_lines.setdefault(problem, line)
    return [(line, problem) for problem, line in first_lines.items()]

# CORE - CIRCLES ---------------------------------------------------------------- #


def shortest_circle(start: Path, imports: Mapping[Path, Mapping[Path, int]]) -> List[Path]:
    """Give the shortest way along imports from a file back to itself, with the file at both ends, or an empty list."""
    came_from: Dict[Path, Path] = {}
    waiting = deque([start])
    while waiting:
        file = waiting.popleft()
        for reached in imports.get(file, {}):
            if reached == start:
                way = [start, file]
                while way[-1] != start:
                    way.append(came_from[way[-1]])
                return way[::-1]
            if reached not in came_from:
                came_from[reached] = file
                waiting.append(reached)
    return []


def circles(imports: Mapping[Path, Mapping[Path, int]]) -> Iterator[List[Path]]:
    """Give one circle of imports for each group of files that all reach each other, from the first file of the group in path order."""
    grouped: Set[Path] = set()
    for file in sorted(imports):
        circle = [] if file in grouped else shortest_circle(file, imports)
        if circle:
            grouped.update(other for other in imports if other == file or _reaches_both_ways(file, other, imports))
            yield circle


def _reaches_both_ways(one: Path, other: Path, imports: Mapping[Path, Mapping[Path, int]]) -> bool:
    """Tell whether two files reach each other along imports."""
    return _reaches(one, other, imports) and _reaches(other, one, imports)


def _reaches(start: Path, goal: Path, imports: Mapping[Path, Mapping[Path, int]]) -> bool:
    """Tell whether a file reaches another along imports."""
    seen, waiting = {start}, [start]
    while waiting:
        for reached in imports.get(waiting.pop(), {}):
            if reached == goal:
                return True
            if reached not in seen:
                seen.add(reached)
                waiting.append(reached)
    return False

# CORE - IMPORT LAYERS ---------------------------------------------------------------- #


def import_layer_findings(files: Sequence[Path], folder: Path, engine_root: Path, minimum_version: Tuple[int, ...]) -> List[Finding]:
    """Report each import of the Python files of the audited folder, the engine or one module, that breaks the order of the parts, then each circle of imports among the files, with each path relative to the folder. A bare import of a file of the folder itself is no installed package."""
    folder, engine_root = Path(folder).resolve(), Path(engine_root).resolve()
    places = [Path(path).resolve() for path in files]
    own_names = {place.stem for place in places}
    findings: List[Finding] = []
    imports: Dict[Path, Dict[Path, int]] = {place: {} for place in places}
    for place in places:
        tree = parse_python(place)
        names = imports_of(tree)
        findings.extend(Finding(AUDIT_NAME, relative_name(folder, place), line, problem) for line, problem in file_problems(place, tree, names, folder, engine_root, minimum_version, own_names))
        for name in (name for name in names if not name.is_type_only):
            for reached in imported_files(name, place, [engine_root]).values():
                if reached in imports:
                    imports[place].setdefault(reached, name.line)
    for circle in circles(imports):
        shown = ", ".join(relative_name(folder, place) for place in circle)
        findings.append(Finding(AUDIT_NAME, relative_name(folder, circle[0]), imports[circle[0]][circle[1]], CIRCLE_MESSAGE.format(files=shown)))
    return findings
