"""The audit `places_of_tests`: where the `__tests__/` and `__fixtures__/` folders of a module, of the library, and of the engine sit, what the folders in them mirror, and the `__init__.py` files that no tests folder holds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator, List, Sequence, Tuple

from .findings import Finding
from .files import FIXTURES_FOLDER, SKIPPED_FOLDERS, TESTS_FOLDER, relative_name

# TYPES ---------------------------------------------------------------- #

# A place inside the audited folder, and what is wrong there.
Problem = Tuple[str, str]

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "places_of_tests"
INIT_FILE_NAME = "__init__.py"
TEST_FOLDER_NAMES = (FIXTURES_FOLDER, TESTS_FOLDER)

# HELPERS ---------------------------------------------------------------- #


def _walk(folder: Path, left_out: Sequence[Path]) -> Iterator[Tuple[Path, List[str], List[str]]]:
    """Walk a folder in name order, giving each folder with its folders and files, never entering fixtures, caches, hidden folders, or the folders left out."""
    skipped = {Path(path) for path in left_out}
    for current, names, files in os.walk(folder):
        here = Path(current)
        names[:] = sorted(name for name in names if name not in SKIPPED_FOLDERS and not name.startswith(".") and here / name not in skipped)
        yield here, list(names), files
        names[:] = [name for name in names if name != FIXTURES_FOLDER]


def unmirrored_problems(folder: Path, part: Path) -> Iterator[Problem]:
    """Find each folder directly in a part's `__tests__/` or `__fixtures__/` that has the name of no folder of the part."""
    for name in TEST_FOLDER_NAMES:
        if not (part / name).is_dir():
            continue
        for entry in sorted((part / name).iterdir()):
            if entry.is_dir() and entry.name not in SKIPPED_FOLDERS and not (part / entry.name).is_dir():
                yield relative_name(folder, entry), f"a folder in {name} mirrors a folder of what it tests, and there is no folder {entry.name}"


def missing_problems(folder: Path, code_parts: Sequence[str]) -> Iterator[Problem]:
    """Find each tests or fixtures folder that the engine's root and its code parts lack: the root has both, and each code part its tests."""
    expected = [TESTS_FOLDER, FIXTURES_FOLDER, *(f"{part}/{TESTS_FOLDER}" for part in code_parts)]
    for place in expected:
        if not (folder / place).is_dir():
            yield place, "the engine has no such folder"


# CORE - PLACES OF TESTS ---------------------------------------------------------------- #


def places_of_tests_findings(folder: Path, module_file: str, code_parts: Sequence[str] = (), left_out: Sequence[Path] = ()) -> List[Finding]:
    """Report each misplaced or unmirrored tests or fixtures folder and each `__init__.py` in a tests folder. A module is a folder with the `module_file`; with `code_parts`, the folder is the engine's root and these are its folders of code."""
    folder = Path(folder)
    parts = {folder / name for name in code_parts}
    problems: List[Problem] = list(missing_problems(folder, code_parts)) if code_parts else []
    # The engine's own tests and fixtures, at its root, check the whole engine and mirror no folder.
    if not code_parts:
        parts.add(folder)
    for here, names, files in _walk(folder, left_out):
        inside = here.relative_to(folder).parts
        in_tests = TESTS_FOLDER in inside
        if not in_tests and (here / module_file).is_file() and not (code_parts and here == folder):
            parts.add(here)
        if in_tests and INIT_FILE_NAME in files:
            problems.append((relative_name(folder, here / INIT_FILE_NAME), f"a {TESTS_FOLDER} folder holds no {INIT_FILE_NAME}"))
        if here in parts:
            problems.extend(unmirrored_problems(folder, here))
        elif here != folder:
            problems.extend(
                (relative_name(folder, here / name), f"{name} belongs at the top of a module, of the library, or of the engine, mirroring its folders")
                for name in names
                if name in TEST_FOLDER_NAMES
            )
    return [Finding(AUDIT_NAME, place, 0, message) for place, message in sorted(problems)]
