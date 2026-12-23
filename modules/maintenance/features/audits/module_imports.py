"""The audit `module_imports`: each Python file of the module that loads code of another module, by an import or by a path given to a loader of files."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import List, Sequence

from baseline.features.modules.module_code import PACKAGES_ROOT
from baseline.file_names import BASELINE_FOLDER_NAME, MODULES_FOLDER_NAME

from .audit_context import AuditContext
from .rules.findings import Finding
from .rules.files import relative_name
from .rules.python_code import PYTHON_SUFFIXES

# CONSTANTS ---------------------------------------------------------------- #

MODULE_IMPORTS = "module_imports"
LOADER_NAMES = ("import_module_file", "load_python_file")
MODULE_PACKAGES = (MODULES_FOLDER_NAME, PACKAGES_ROOT)
ENGINE_MODULES_TEXT = "engine:modules/"
MODULES_CONSTANT_NAME = "MODULES_FOLDER_NAME"

# A module's own `content` and `features` folders with the folder inside them, as a path text names them, since a module may have the same name.
OWN_FOLDERS_PATTERN = re.compile(r"""(?<!modules/)(?<!modules' / ')\b(content|features)\b(['"]? ?/ ?['"]?[\w-]+)?""")

# The module `content` as a path text names it: `content` followed directly by a folder of a module's root, which no own `content` folder holds.
CONTENT_MODULE_NAME = "content"
MODULE_ROOT_FOLDERS = ("features", "content", "docs", "audit", "__tests__", "__fixtures__")
CONTENT_MODULE_PATTERN = re.compile(rf"""(?<=['"/]){CONTENT_MODULE_NAME}(?:['"]? ?/ ?['"]?|['"], ['"])(?:{"|".join(MODULE_ROOT_FOLDERS)})(?![\w-])""")

# HELPERS ---------------------------------------------------------------- #


def imports_modules(node: ast.AST) -> bool:
    """Tell whether a node imports from a package that holds the modules."""
    if isinstance(node, ast.Import):
        names = [alias.name for alias in node.names]
    else:
        names = [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
    return any(name.split(".")[0] in MODULE_PACKAGES for name in names)


def is_loader_call(node: ast.AST) -> bool:
    """Tell whether a node calls a loader of files, by its name or as an attribute."""
    if not isinstance(node, ast.Call):
        return False
    called = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""
    return called in LOADER_NAMES


def names_other_module(call: ast.Call, others: Sequence[str]) -> bool:
    """Tell whether the path given to a loader names the modules folder or the folder of another module."""
    text = ast.unparse(call.args[0]) if call.args else ""
    if re.search(rf"\b{MODULES_CONSTANT_NAME}\b", text) or ENGINE_MODULES_TEXT in text:
        return True
    if CONTENT_MODULE_NAME in others and CONTENT_MODULE_PATTERN.search(text):
        return True
    text = OWN_FOLDERS_PATTERN.sub("", text)
    return any(re.search(rf"(?<=['\"/]){re.escape(name)}(?=['\"/])", text) for name in others)


# CORE - MODULE IMPORTS ---------------------------------------------------------------- #


def file_findings(path: Path, folder: Path, others: Sequence[str]) -> List[Finding]:
    """Report each line of one Python file that loads code of another module."""
    try:
        nodes = list(ast.walk(ast.parse(path.read_text(encoding="utf-8"))))
    except (OSError, SyntaxError, ValueError):
        return []
    found = [(node.lineno, "the file imports from the package of the modules") for node in nodes if imports_modules(node)]
    found += [(node.lineno, "the file loads code with a path that names another module") for node in nodes if is_loader_call(node) and names_other_module(node, others)]
    return [Finding(MODULE_IMPORTS, relative_name(folder, path), number, message) for number, message in sorted(found)]


def find_module_imports(context: AuditContext) -> List[Finding]:
    """Report each line of the module's Python files, tests included, that loads code of another module."""
    folder = context.target.folder
    others = [module.name for module in context.known_modules if module != folder and module.name != BASELINE_FOLDER_NAME]
    return [finding for path in context.target.files(PYTHON_SUFFIXES) for finding in file_findings(path, folder, others)]
