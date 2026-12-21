"""The audit `module_form`: each folder of the engine's `modules/` that is no module, has a field in its `module.json` that a module never has, a name other than its folder's, an `engine_version` other than the engine's version, or lacks its `README.md` or `MAINTENANCE.md`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from baseline.file_names import ENGINE_VERSION_FILE_NAME, MODULE_FILE_NAME
from baseline.modules.engine_version import read_engine_version
from lib.audits.findings import Finding
from lib.files.files import read_json_object
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
module_folders = engine_files.module_folders
relative_name = engine_files.relative_name
touches = engine_files.touches

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "module_form"
MODULE_FIELDS = ("content_types", "engine_version", "name", "options", "scripts")
REQUIRED_DOCUMENTS = ("MAINTENANCE.md", "README.md")

# HELPERS ---------------------------------------------------------------- #


def engine_version_text(root: Path) -> Optional[str]:
    """Give the engine's version as text, or None when the version file is missing or unusable."""
    try:
        return str(read_engine_version(str(root)))
    except ValueError:
        return None


def declaration_problems(declaration: dict, folder_name: str, version: Optional[str]) -> List[str]:
    """List what is wrong with a module's declaration: each unknown field, a name other than the folder's, and an engine version other than the engine's."""
    problems = [f"{MODULE_FILE_NAME} has the field {field}, which a module never has" for field in sorted(declaration) if field not in MODULE_FIELDS]
    if declaration.get("name") != folder_name:
        problems.append(f"the name in {MODULE_FILE_NAME} is not the folder's name {folder_name}")
    if version is not None and declaration.get("engine_version") != version:
        problems.append(f"the engine_version in {MODULE_FILE_NAME} is not the engine's version in {ENGINE_VERSION_FILE_NAME}")
    return problems


def module_problems(folder: Path, version: Optional[str]) -> List[str]:
    """List what is wrong with one folder of `modules/` as a module."""
    if not (folder / MODULE_FILE_NAME).is_file():
        return [f"the folder has no {MODULE_FILE_NAME}, so it is no module"]
    try:
        declaration = read_json_object(folder / MODULE_FILE_NAME)
    except (OSError, ValueError) as error:
        return [f"{MODULE_FILE_NAME} cannot be read: {error}"]
    problems = declaration_problems(declaration, folder.name, version)
    return problems + [f"the module has no {name}" for name in REQUIRED_DOCUMENTS if not (folder / name).is_file()]


# CORE - MODULE FORM ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report each way in which a folder of the engine's `modules/` differs from the form of a module."""
    version = engine_version_text(context.root)
    findings: List[Finding] = []
    for folder in module_folders(context.root):
        if touches(folder, context.limits):
            findings.extend(Finding(AUDIT_NAME, relative_name(context.root, folder), 0, problem) for problem in module_problems(folder, version))
    return findings
