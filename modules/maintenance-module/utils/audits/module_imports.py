"""The audit `module_imports`: each Python file of the module that loads code of another module, by an import of `modules.` or by a path given to `load_python_file` that names the modules folder or the folder of another module."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Sequence

from baseline.file_names import MODULES_FOLDER_NAME
from lib.audits.findings import Finding
from lib.audits.inventory import list_text_files, relative_name
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "module_imports"
LOADER_NAME = "load_python_file"
ENGINE_MODULES_TEXT = "engine:modules/"
MODULES_CONSTANT_NAME = "MODULES_FOLDER_NAME"

# HELPERS ---------------------------------------------------------------- #


def other_module_names(engine_root: Path, own: Path) -> List[str]:
    """List the folder names of the engine's modules other than the one audited."""
    modules = engine_root / MODULES_FOLDER_NAME
    return sorted(path.name for path in modules.iterdir() if path.is_dir() and path.name != own.name) if modules.is_dir() else []


def imports_modules(node: ast.AST) -> bool:
    """Tell whether a node is an import of the package `modules`."""
    names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
    return any(name == MODULES_FOLDER_NAME or name.startswith(f"{MODULES_FOLDER_NAME}.") for name in names)


def is_loader_call(node: ast.AST) -> bool:
    """Tell whether a node calls `load_python_file`, by its name or as an attribute."""
    if not isinstance(node, ast.Call):
        return False
    function = node.func
    return (isinstance(function, ast.Name) and function.id == LOADER_NAME) or (isinstance(function, ast.Attribute) and function.attr == LOADER_NAME)


def names_other_module(call: ast.Call, others: Sequence[str]) -> bool:
    """Tell whether the path given to a loader call names the modules folder, the text `engine:modules/`, or the folder of another module."""
    text = ast.unparse(call.args[0]) if call.args else ""
    if re.search(rf"\b{MODULES_CONSTANT_NAME}\b", text) or ENGINE_MODULES_TEXT in text:
        return True
    return any(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) for name in others)


# CORE - MODULE IMPORTS ---------------------------------------------------------------- #


def file_findings(path: Path, folder: Path, others: Sequence[str]) -> List[Finding]:
    """Report each line of one Python file that loads code of another module."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError):
        return []
    found = [(node.lineno, "the file imports from the modules package") for node in ast.walk(tree) if imports_modules(node)]
    found += [(node.lineno, "the file loads code with a path that names another module") for node in ast.walk(tree) if is_loader_call(node) and names_other_module(node, others)]
    return [Finding(AUDIT_NAME, relative_name(folder, path), number, message) for number, message in sorted(found)]


def run(context: AuditContext) -> List[Finding]:
    """Report each Python file of the module, fixtures left out, that loads code of another module."""
    folder = context.target.folder
    others = other_module_names(context.engine_root, folder)
    return [finding for path in list_text_files(folder, (".py",), with_fixtures=False) for finding in file_findings(path, folder, others)]
