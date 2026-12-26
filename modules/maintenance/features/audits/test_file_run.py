"""Running one test file alone, within a time limit, in its own process group and a temporary home folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from lib.runs.process_tree import run_within
from lib.runs.text_streams import STREAM_ENCODING, with_stream_encoding

# CONSTANTS ---------------------------------------------------------------- #

# Every variable of an engine session starts with this prefix, so a run starts with none of them.
SESSION_VARIABLE_PREFIX = "ENGINE_"

# The line that unittest sums a run up with, with the number of tests that ran.
SUMMARY_LINE = re.compile(r"Ran (\d+) tests? in ")

# CORE - TEST FILE RUN ---------------------------------------------------------------- #


def run_environment(home: Path, import_folders: Sequence[Path] = ()) -> Dict[str, str]:
    """Give the environment of a test run: the caller's, without the variables of a session, with `home` as the home folder, no bytecode written, and any `import_folders` on the import path."""
    environment = {name: value for name, value in os.environ.items() if not name.startswith(SESSION_VARIABLE_PREFIX)}
    environment.update(HOME=str(home), USERPROFILE=str(home), PYTHONDONTWRITEBYTECODE="1")
    if import_folders:
        environment["PYTHONPATH"] = os.pathsep.join(str(folder) for folder in import_folders)
    return environment


def test_target(engine_root: Path, test_file: Path) -> Tuple[str, List[Path]]:
    """Give what to name to unittest, and the folders to import from. A file inside the engine is named by its path from the engine's root. A file outside it, such as a module kept elsewhere, is named by its stem, with the engine's root and its own folder on the import path."""
    try:
        return str(test_file.resolve().relative_to(engine_root.resolve())), []
    except ValueError:
        return test_file.stem, [engine_root, test_file.resolve().parent]


def run_test_file(engine_root: Path, test_file: Path, timeout_seconds: int, home: Path) -> Optional[str]:
    """Run one test file from the engine's root. Give None when it passes, else the reason in one line: the last line of its output, that it ran no test, or that it went over its time limit."""
    name, import_folders = test_target(engine_root, test_file)
    environment = with_stream_encoding(run_environment(home, import_folders))
    try:
        done = run_within([sys.executable, "-B", "-m", "unittest", name], timeout_seconds, cwd=str(engine_root), env=environment, stderr=subprocess.STDOUT, encoding=STREAM_ENCODING, errors="replace")
    except subprocess.TimeoutExpired:
        return f"ran over its time limit of {timeout_seconds} seconds"
    lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
    counts = [found.group(1) for found in map(SUMMARY_LINE.match, lines) if found]
    if counts and counts[-1] == "0":
        return "ran no test"
    if done.returncode == 0:
        return None
    return lines[-1] if lines else f"exited with code {done.returncode}"
