"""The scripted audits that judge a module only, those that need no file of their own included."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Dict, List, Set

from baseline.features.content.gather import LIMITS_OPTION
from baseline.file_names import LIB_FOLDER_NAME, MODULE_FILE_NAME
from lib.audits import missing_tests
from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, TESTS_FOLDER, list_text_files, read_lines, relative_name
from lib.documents.item import MARKDOWN_SUFFIX, README_FILE
from lib.documents.markers import WHEN, read_markers
from lib.options.options_table import START_LINE, replace_options_table
from lib.runs.test_file_run import run_test_file

from .audit_context import AuditContext
from .declared import OPTIONS_FIELD, declared_object, option_names, table_options
from .layout import LAYOUT, find_layout
from .module_imports import MODULE_IMPORTS, find_module_imports
from .references import REFERENCES, find_references
from .shared_audits import Audit
from .wired_copy import NAME_CLASHES, VALIDITY, find_name_clashes, find_validity

# CONSTANTS ---------------------------------------------------------------- #

OPTIONS_TABLE = "options_table"
TESTS = "tests"
UNUSED_OPTIONS = "unused_options"
TEST_FILE_PREFIX = "test_"
CONTENT_FOLDER = "content"
# A constant of Python that holds one name, such as `WAIT_OPTION = "wait_seconds"`.
NAME_CONSTANT = re.compile(r"^([A-Z][A-Z0-9_]*) = [\"'](\w+)[\"']$")

# The audits that judge the module as the session's profile loads it.
SESSION_AUDITS = (NAME_CLASHES, VALIDITY)

# HELPERS ---------------------------------------------------------------- #


def _library_constants(engine_root: Path) -> Dict[str, List[str]]:
    """Give, for each name that constants of the engine's library hold, the names of those constants."""
    found: Dict[str, List[str]] = {}
    for path in list_text_files(engine_root / LIB_FOLDER_NAME, (".py",), with_tests=False):
        for constant, value in (match.groups() for match in map(NAME_CONSTANT.match, read_lines(path)) if match):
            found.setdefault(value, []).append(constant)
    return found


def _marked_options(context: AuditContext) -> Set[str]:
    """Give each option that a `when` marker in the markdown of the module's content names."""
    content = context.target.folder / CONTENT_FOLDER
    paths = [path for path in context.target.files((MARKDOWN_SUFFIX,), with_tests=False) if content in path.parents]
    return {marker.name for path in paths for marker in read_markers("\n".join(read_lines(path)))[0] if marker.kind == WHEN}


# CORE - AUDITS ---------------------------------------------------------------- #


def find_options_table(context: AuditContext) -> List[Finding]:
    """Report a README whose generated table of options differs from `module.json`. A README without the table's marker lines is not judged."""
    lines = read_lines(context.target.folder / README_FILE)
    if START_LINE not in lines:
        return []
    readme = "\n".join(lines)
    try:
        current = replace_options_table(readme, table_options(declared_object(context.target.folder)))
    except ValueError as error:
        return [Finding(OPTIONS_TABLE, README_FILE, 0, f"the table cannot be checked: {error}")]
    return [] if current == readme else [Finding(OPTIONS_TABLE, README_FILE, 0, f"the generated table of options differs from {MODULE_FILE_NAME}")]


def find_tests(context: AuditContext) -> List[Finding]:
    """Run the module's test files one at a time, each with a temporary home folder, and report each that fails or goes over the time limit."""
    folder = context.target.folder
    files = [path for path in context.target.files((".py",)) if path.name.startswith(TEST_FILE_PREFIX) and TESTS_FOLDER in path.relative_to(folder).parts and context.is_within_limits(path)]
    with tempfile.TemporaryDirectory(prefix="audit-tests-home-") as home:
        problems = [(path, run_test_file(context.engine_root, path, context.test_timeout_seconds, Path(home))) for path in files]
    return [Finding(TESTS, relative_name(folder, path), 0, problem) for path, problem in problems if problem]


def find_unused_options(context: AuditContext) -> List[Finding]:
    """Report each option of the module that no code of it names, itself or by a constant of `lib/` that holds its name, and no `when` marker of its content names. The baseline reads the limits of a module that handles content-types."""
    declared = declared_object(context.target.folder)
    code = "\n".join(line for path in context.target.files(CODE_SUFFIXES, with_tests=False) for line in read_lines(path))
    read_by_baseline = (LIMITS_OPTION,) if declared.get("content_types") else ()
    marked = _marked_options(context)
    constants = _library_constants(context.engine_root)
    return [
        Finding(UNUSED_OPTIONS, MODULE_FILE_NAME, 0, f"no code of the module names the option {dotted}")
        for dotted, name in option_names(declared)
        if name not in read_by_baseline
        and not any(mark == dotted or mark.startswith(f"{dotted}.") for mark in marked)
        and not any(re.search(rf"\b{re.escape(word)}\b", code) for word in (name, *constants.get(name, ())))
    ]


# The audits by name, in the order they run.
MODULE_AUDITS: Dict[str, Audit] = {
    LAYOUT: find_layout,
    missing_tests.AUDIT_NAME: lambda context: missing_tests.missing_test_findings(context.target.folder),
    MODULE_IMPORTS: find_module_imports,
    NAME_CLASHES: find_name_clashes,
    OPTIONS_TABLE: find_options_table,
    REFERENCES: find_references,
    TESTS: find_tests,
    UNUSED_OPTIONS: find_unused_options,
    VALIDITY: find_validity,
}
