"""The audit `generated_documents`: each module README that holds the generated table of options, whose table differs from the one that the module's `options` give."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from baseline.file_names import MODULE_FILE_NAME
from lib.audits.findings import Finding
from lib.files.files import read_json_object
from lib.files.python_file import load_python_file
from lib.options.options_table import START_LINE, OptionsTableError, replace_options_table

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
module_folders = engine_files.module_folders
relative_name = engine_files.relative_name
touches = engine_files.touches

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "generated_documents"
README_NAME = "README.md"
OPTIONS_KEY = "options"

# HELPERS ---------------------------------------------------------------- #


def read_text(path: Path) -> Optional[str]:
    """Read a file as text, or None when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None


def table_problem(folder: Path, readme: str) -> Optional[str]:
    """Give what is wrong with the README's generated table, or None when it is current."""
    try:
        options = read_json_object(folder / MODULE_FILE_NAME).get(OPTIONS_KEY, {})
    except (OSError, ValueError) as error:
        return f"the table cannot be checked, since {MODULE_FILE_NAME} cannot be read: {error}"
    if not isinstance(options, dict):
        return f"the table cannot be checked, since the {OPTIONS_KEY} of {MODULE_FILE_NAME} are no object"
    try:
        wanted = replace_options_table(readme, options)
    except OptionsTableError as error:
        return f"the table cannot be checked: {error}"
    return None if wanted == readme else "the generated table of options is not current"


# CORE - GENERATED DOCUMENTS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Check the generated table of options of each module README inside the limits of the run."""
    findings: List[Finding] = []
    for folder in module_folders(context.root):
        path = folder / README_NAME
        readme = read_text(path) if (folder / MODULE_FILE_NAME).is_file() and touches(path, context.limits) else None
        if readme is None or START_LINE not in readme.split("\n"):
            continue
        problem = table_problem(folder, readme)
        if problem:
            findings.append(Finding(AUDIT_NAME, relative_name(context.root, path), 0, problem))
    return findings
