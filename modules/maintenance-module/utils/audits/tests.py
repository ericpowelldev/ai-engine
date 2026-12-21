"""The audit `tests`: a test file of the module that fails or goes over its time limit. Each file runs alone, one at a time, with a temporary home folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

from baseline.launching.variables import SESSION_VARIABLES
from lib.audits.findings import Finding
from lib.audits.inventory import TESTS_FOLDER, list_audited_files
from lib.files.python_file import load_python_file

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "tests"
TEST_FILE_PREFIX = "test_"
SHOWN_OUTPUT_LINES = 6

# HELPERS ---------------------------------------------------------------- #


def test_files_of(folder: Path) -> List[Path]:
    """List the module's test files: Python files that start with `test_` inside a tests folder."""
    return [
        path
        for path in list_audited_files(folder, suffixes=(".py",))
        if path.name.startswith(TEST_FILE_PREFIX) and TESTS_FOLDER in path.relative_to(folder).parts
    ]


def run_environment(engine_root: Path, test_folder: Path, home: Path) -> dict:
    """Give the environment of one test run: none of the session's variables, the engine's root and the test's folder on the import path, and a temporary home folder."""
    environment = {name: value for name, value in os.environ.items() if name not in SESSION_VARIABLES}
    environment.update(
        HOME=str(home),
        USERPROFILE=str(home),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONPATH=os.pathsep.join([str(engine_root), str(test_folder)]),
    )
    return environment


def stop_process(process: "subprocess.Popen[str]") -> None:
    """Kill a test run and everything it started."""
    if hasattr(os, "killpg"):
        os.killpg(process.pid, signal.SIGKILL)
    else:
        process.kill()


def run_test_file(context: AuditContext, path: Path, home: Path) -> Optional[str]:
    """Run one test file with the time limit, and give why it failed, or None when it passed."""
    process = subprocess.Popen(
        [sys.executable, "-B", "-m", "unittest", path.stem],
        cwd=str(context.engine_root),
        env=run_environment(context.engine_root, path.parent, home),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    try:
        output, _ = process.communicate(timeout=context.test_timeout_seconds)
    except subprocess.TimeoutExpired:
        stop_process(process)
        process.communicate()
        return f"the run went over {context.test_timeout_seconds} seconds and was stopped"
    if process.returncode == 0:
        return None
    tail = " | ".join(line.strip() for line in output.strip().splitlines()[-SHOWN_OUTPUT_LINES:] if line.strip())
    return f"the run failed with exit code {process.returncode}: {tail}"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Run the test files in order, one at a time, and report each that fails or goes over the time limit."""
    folder = context.target.folder
    findings: List[Finding] = []
    with tempfile.TemporaryDirectory(prefix="audit-tests-home-") as home:
        for path in test_files_of(folder):
            problem = run_test_file(context, path, Path(home))
            if problem:
                findings.append(Finding(AUDIT_NAME, path.relative_to(folder).as_posix(), 0, problem))
    return findings
