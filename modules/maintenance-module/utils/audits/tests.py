"""The audit `tests`: a test file of the module that fails or goes over its time limit. Each file runs alone, one at a time, with a temporary home folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import TESTS_FOLDER, list_audited_files
from lib.files.python_file import load_python_file
from lib.runs.test_file_run import run_test_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "tests"
TEST_FILE_PREFIX = "test_"

# HELPERS ---------------------------------------------------------------- #


def test_files_of(folder: Path) -> List[Path]:
    """List the module's test files: Python files that start with `test_` inside a tests folder."""
    return [
        path
        for path in list_audited_files(folder, suffixes=(".py",))
        if path.name.startswith(TEST_FILE_PREFIX) and TESTS_FOLDER in path.relative_to(folder).parts
    ]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Run the test files in order, one at a time, and report each that fails or goes over the time limit."""
    folder = context.target.folder
    findings: List[Finding] = []
    with tempfile.TemporaryDirectory(prefix="audit-tests-home-") as home:
        for path in test_files_of(folder):
            problem = run_test_file(context.engine_root, path, context.test_timeout_seconds, Path(home))
            if problem:
                findings.append(Finding(AUDIT_NAME, path.relative_to(folder).as_posix(), 0, problem))
    return findings
