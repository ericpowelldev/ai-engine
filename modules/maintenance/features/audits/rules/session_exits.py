"""The audit `session_exits`: each line that ends the process in code that is no script of its own. A problem found while wiring is a wiring issue and a session goes on, so only a script ends: one of a `scripts/` folder or that a module names, the engine's entry script with the code behind it, and what a brand of agent starts from its wiring."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
from pathlib import Path
from typing import Collection, List, Sequence, Set, Tuple

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.file_names import BASELINE_FOLDER_NAME
from lib.documents.item import SCRIPTS_FOLDER
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

from .findings import Finding
from .files import TESTS_FOLDER, relative_name
from .neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER
from .python_code import function_labels, last_name, nodes_of, parse_python

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "session_exits"

# The folder of the code behind the engine's entry script, from the engine's root.
ENTRY_FOLDER = Path(BASELINE_FOLDER_NAME, "features", "entry")

EXIT_ERROR = "SystemExit"
EXIT_MODULES = {"os": ("_exit", "abort"), "sys": ("exit",)}
BUILT_IN_EXITS = ("exit", "quit")
ENDS_MESSAGE = "{holder} ends the process with {name}, in code that is no script"

# HELPERS ---------------------------------------------------------------- #


def is_brand_wiring(folders: Sequence[str]) -> bool:
    """Tell whether the folders of a file lead through the wiring for one brand, `features/<feature>/wiring/<brand>/`."""
    return any(
        start == FEATURES_FOLDER_NAME and wiring == WIRING_FOLDER and brand != SHARED_WIRING_FOLDER
        for start, _feature, wiring, brand in zip(folders, folders[1:], folders[2:], folders[3:])
    )


def may_exit(file: Path, folder: Path, engine_root: Path, scripts: Collection[Path]) -> bool:
    """Tell whether a file is started on its own, so that ending the process ends no session."""
    folders = file.relative_to(folder).parts[:-1]
    if SCRIPTS_FOLDER in folders or TESTS_FOLDER in folders or is_brand_wiring(folders) or file in scripts:
        return True
    return file == engine_root / ENTRY_SCRIPT_FILE_NAME or engine_root / ENTRY_FOLDER in file.parents


def exit_names(tree: ast.Module) -> Set[str]:
    """Give the bare names by which a call in a file ends the process: Python's own ones that the file does not define, and those it imports."""
    defined = {node.name for node in nodes_of(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    defined |= {node.id for node in nodes_of(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    defined |= {node.arg for node in nodes_of(tree) if isinstance(node, ast.arg)}
    imported = {
        alias.asname or alias.name
        for node in nodes_of(tree)
        if isinstance(node, ast.ImportFrom) and node.module in EXIT_MODULES
        for alias in node.names
        if alias.name in EXIT_MODULES[node.module]
    }
    return (set(BUILT_IN_EXITS) - defined) | imported


def exit_problems(tree: ast.Module) -> List[Tuple[int, str]]:
    """List each line of a file that ends the process, with the function that does and the name by which it does."""
    names, labels = exit_names(tree), function_labels(tree)
    found: Set[Tuple[int, str]] = set()
    for node in nodes_of(tree):
        ending = ""
        if isinstance(node, ast.Raise):
            raised = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            if last_name(raised) == EXIT_ERROR:
                ending = EXIT_ERROR
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            module = last_name(node.func.value)
            if node.func.attr in EXIT_MODULES.get(module, ()):
                ending = f"{module}.{node.func.attr}"
        elif isinstance(node, ast.Call) and last_name(node.func) in names:
            ending = last_name(node.func)
        if ending:
            found.add((node.lineno, ENDS_MESSAGE.format(holder=labels[id(node)], name=ending)))
    return sorted(found)


# CORE - SESSION EXITS ---------------------------------------------------------------- #


def session_exit_findings(files: Sequence[Path], folder: Path, engine_root: Path, scripts: Collection[Path] = ()) -> List[Finding]:
    """Report each line of the Python files that ends the process where no script of its own runs, with each path relative to the folder. The scripts are the paths of the files that the module names as its scripts, wherever they sit."""
    folder, engine_root = Path(folder).resolve(), Path(engine_root).resolve()
    started = {Path(script).resolve() for script in scripts}
    return [
        Finding(AUDIT_NAME, relative_name(folder, place), line, message)
        for place in (Path(path).resolve() for path in files)
        if not may_exit(place, folder, engine_root, started)
        for line, message in exit_problems(parse_python(place))
    ]
