"""Tests that every Python file of the engine's modules loads the other files of its module by their paths: no file uses `sys.path` or `sys.modules`, and no file imports a file of its own module by the file's bare name. Fixtures are data, and are not read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import os
import tempfile
import unittest
from pathlib import Path
from typing import List, NamedTuple, Set

from baseline.__tests__.engine_test_helpers import write_text
from baseline.file_names import ENGINE_ROOT as BASE_ENGINE_ROOT, MODULES_FOLDER_NAME
from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER

# TYPES ---------------------------------------------------------------- #


class Problem(NamedTuple):
    """A line of a module's file that finds a file by a bare name: the file's path from the folder that holds the module, its line, and what the line uses."""

    file: str
    line: int
    used: str


# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(BASE_ENGINE_ROOT)
PYTHON_SUFFIX = ".py"
SYS_MODULE_NAME = "sys"

# The attributes of `sys` through which a file finds or drops another file by a bare name.
IMPORT_STATE_ATTRIBUTES = ("modules", "path")

# HELPERS ---------------------------------------------------------------- #


def module_folders(modules_folder: Path) -> List[Path]:
    """List the folders directly in a modules folder, each one module, leaving out the cache."""
    return sorted(path for path in modules_folder.iterdir() if path.is_dir() and path.name != CACHE_FOLDER)


def module_python_files(module_folder: Path) -> List[Path]:
    """List the Python files of a module, looking inside no fixtures folder and no cache."""
    found: List[Path] = []
    for current, names, files in os.walk(module_folder):
        names[:] = sorted(name for name in names if name not in (FIXTURES_FOLDER, CACHE_FOLDER))
        found.extend(Path(current) / name for name in sorted(files) if name.endswith(PYTHON_SUFFIX))
    return found


def import_state_used(node: ast.AST) -> List[str]:
    """Give `sys.path` or `sys.modules` when a node uses it, as an attribute of `sys` or in an import from `sys`, else nothing."""
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == SYS_MODULE_NAME and node.attr in IMPORT_STATE_ATTRIBUTES:
        return [f"{SYS_MODULE_NAME}.{node.attr}"]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module == SYS_MODULE_NAME:
        return [f"{SYS_MODULE_NAME}.{alias.name}" for alias in node.names if alias.name in IMPORT_STATE_ATTRIBUTES]
    return []


def bare_names_imported(node: ast.AST) -> List[str]:
    """Give the first part of each name that an absolute import names, or nothing for any other node."""
    if isinstance(node, ast.Import):
        return [alias.name.split(".")[0] for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return [node.module.split(".")[0]]
    return []


def file_problems(path: Path, sibling_names: Set[str], modules_folder: Path) -> List[Problem]:
    """List each use of `sys.path` or `sys.modules` in a file, and each import of a file of its own module by the file's bare name."""
    where = path.relative_to(modules_folder).as_posix()
    problems: List[Problem] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        used = import_state_used(node) + [name for name in bare_names_imported(node) if name in sibling_names]
        problems.extend(Problem(where, node.lineno, item) for item in used)
    return problems


def module_problems(module_folder: Path) -> List[Problem]:
    """List the problems of every Python file of a module, in order of file and line. The bare names of a module are the names of all its Python files outside its fixtures."""
    files = module_python_files(module_folder)
    sibling_names = {path.stem for path in files}
    return sorted(problem for path in files for problem in file_problems(path, sibling_names, module_folder.parent))


# CORE - TESTS ---------------------------------------------------------------- #


class ScriptsLoadByPathTest(unittest.TestCase):
    def test_no_module_file_uses_the_import_path_or_imports_a_file_of_its_module_by_a_bare_name(self) -> None:
        modules = module_folders(ENGINE_ROOT / MODULES_FOLDER_NAME)
        self.assertTrue(modules)
        self.assertEqual([problem for module in modules for problem in module_problems(module)], [])

    def test_the_check_finds_each_use_and_each_bare_import_and_reads_no_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            module = Path(temporary) / "seed-library"
            labels = module / "utils" / "labels"
            write_text(labels / "label_text.py", "VALUE = 1\n")
            write_text(labels / "print_labels.py", "import sys\nsys.path.insert(0, 'labels')\nimport label_text\nfrom label_text import VALUE\n\n\ndef late():\n    import label_text.parts\n")
            write_text(module / "wiring" / "shared" / "connectors.py", "import json\nfrom . import label_hooks\nfrom lib.files.python_file import load_python_file\n")
            write_text(module / "wiring" / "shared" / "label_hooks.py", "from sys import modules\n")
            write_text(module / FIXTURES_FOLDER / "planted.py", "import sys\nimport label_text\nsys.path.append('labels')\n")
            found = {(problem.file, problem.line) for problem in module_problems(module)}
        printing = "seed-library/utils/labels/print_labels.py"
        self.assertEqual(found, {(printing, 2), (printing, 3), (printing, 4), (printing, 8), ("seed-library/wiring/shared/label_hooks.py", 1)})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
