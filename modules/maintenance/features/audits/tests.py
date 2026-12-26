"""The audit `tests`: each test file of a module or of the engine, run alone, that fails, runs no test, or goes over the time limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import List

from lib.files.files import temporary_folder

from .audit_context import AuditContext
from .rules.findings import Finding
from .rules.files import TESTS_FOLDER, relative_name
from .rules.python_code import PYTHON_SUFFIXES
from .target import AuditTarget
from .test_file_run import run_test_file

# CONSTANTS ---------------------------------------------------------------- #

TESTS = "tests"
TEST_FILE_PREFIX = "test_"

# HELPERS ---------------------------------------------------------------- #


def list_test_files(target: AuditTarget) -> List[Path]:
    """List the test files of the target, those of its fixtures left out."""
    return [path for path in target.files(PYTHON_SUFFIXES) if path.name.startswith(TEST_FILE_PREFIX) and TESTS_FOLDER in path.relative_to(target.folder).parts]


# CORE - TESTS ---------------------------------------------------------------- #


def find_tests(context: AuditContext) -> List[Finding]:
    """Run the target's test files inside the limits one at a time, each with a temporary home folder, and report each that fails, runs no test, or goes over the time limit."""
    files = [path for path in list_test_files(context.target) if context.is_within_limits(path)]
    with temporary_folder("audit-tests-home-") as home:
        problems = [(path, run_test_file(context.engine_root, path, context.test_timeout_seconds, home)) for path in files]
    return [Finding(TESTS, relative_name(context.target.folder, path), 0, problem) for path, problem in problems if problem]
