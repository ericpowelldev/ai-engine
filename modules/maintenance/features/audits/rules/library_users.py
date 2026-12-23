"""The audit `library_users`: each file of the library that fewer than two parts of the engine reach, and each that runs a job of its own. A form that one part reaches is left out, since the modules of the architects rely on it. A part is the baseline or a module, and reaches a file by an import or through the files of the library that it imports."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set

from .findings import Finding
from .files import list_text_files, relative_name
from .python_code import FUNCTION_NODES, PYTHON_SUFFIX, imported_files, imports_of, last_name, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "library_users"
FORMS_FOLDER = "forms"
MAIN_NAME = "__main__"
MAIN_FUNCTION = "main"

UNUSED_MESSAGE = "no part of the engine uses the file"
ONE_USER_MESSAGE = "only {part} uses the file, and the library holds what more than one part needs"
JOB_MESSAGE = "the file runs a job of its own"

# HELPERS ---------------------------------------------------------------- #


def job_line(tree: ast.Module) -> Optional[int]:
    """Give the line where a file starts a job: its main block, or a call of its `main` at the top level, or None."""
    for node in tree.body:
        asks_for_main = isinstance(node, ast.If) and any(isinstance(part, ast.Constant) and part.value == MAIN_NAME for part in ast.walk(node.test))
        calls_main = not isinstance(node, (*FUNCTION_NODES, ast.ClassDef)) and any(isinstance(part, ast.Call) and last_name(part.func) == MAIN_FUNCTION for part in ast.walk(node))
        if asks_for_main or calls_main:
            return node.lineno
    return None


def files_reached(file: Path, root: Path) -> Set[Path]:
    """Give the Python files that the absolute imports of a file reach from the engine's root."""
    return {reached.resolve() for name in imports_of(parse_python(file)) if not name.level for reached in imported_files(name, file, [root]).values()}


def reached_through(starts: Iterable[Path], imports: Dict[Path, Set[Path]]) -> Set[Path]:
    """Give the files of the library that some files are or import, at any distance."""
    found: Set[Path] = set()
    waiting = [file for file in starts if file in imports]
    while waiting:
        file = waiting.pop()
        if file not in found:
            found.add(file)
            waiting.extend(reached for reached in imports[file] if reached in imports)
    return found


def part_label(part: Path, root: Path) -> str:
    """Give the path of a part from the engine's root, or the name of its folder when it lies elsewhere."""
    return relative_name(root, part) if root in part.parents else part.name


# CORE - USERS ---------------------------------------------------------------- #


def users_of(imports: Dict[Path, Set[Path]], parts: Sequence[Path], root: Path) -> Dict[Path, List[str]]:
    """Give the parts that reach each file of the library, by their labels. The tests and the fixtures of a part are no user."""
    users: Dict[Path, List[str]] = {file: [] for file in imports}
    for part in parts:
        starts = {reached for path in list_text_files(part, (PYTHON_SUFFIX,), with_tests=False) for reached in files_reached(path, root)}
        for file in reached_through(starts, imports):
            users[file].append(part_label(part, root))
    return users


# CORE - LIBRARY USERS ---------------------------------------------------------------- #


def library_user_findings(files: Sequence[Path], root: Path, parts: Sequence[Path]) -> List[Finding]:
    """Report each of the library's files that no part uses, or only one part where it is no form, and each that runs a job, with each path relative to the engine's root. The files are those of the library without its tests, and the parts are the folders of the baseline and of the modules."""
    root = Path(root).resolve()
    places = [Path(path).resolve() for path in files]
    trees = {place: tree for place in places for tree in [parse_python(place)] if tree.body}
    imports = {place: files_reached(place, root) for place in trees}
    users = users_of(imports, list(dict.fromkeys(Path(part).resolve() for part in parts)), root)
    findings: List[Finding] = []
    for place, tree in trees.items():
        found = users[place]
        if not found or (len(found) == 1 and place.parent.name != FORMS_FOLDER):
            message = ONE_USER_MESSAGE.format(part=found[0]) if found else UNUSED_MESSAGE
            findings.append(Finding(AUDIT_NAME, relative_name(root, place), 0, message))
        job = job_line(tree)
        if job is not None:
            findings.append(Finding(AUDIT_NAME, relative_name(root, place), job, JOB_MESSAGE))
    return findings
