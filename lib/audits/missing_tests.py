"""The audit `missing_tests`: each folder of a module's wiring for one brand, and each script in a `scripts/` folder, that no test in the mirrored folder of the module's `__tests__/` proves. A Python script that only runs a shell script beside it as a check is proven with that shell script."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from lib.audits.findings import Finding
from lib.audits.inventory import CODE_SUFFIXES, TESTS_FOLDER, list_text_files, relative_name
from lib.audits.neutral_parts import brand_folders

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "missing_tests"
# A Python script that runs a shell script beside it through the engine's runner of bash checks.
BASH_ADAPTER_IMPORT = re.compile(r"^from lib\.runs\.bash_check import\b", re.MULTILINE)
BASH_ADAPTER_TARGET = re.compile(r"with_name\(\s*[\"']([\w.-]+\.sh)[\"']\s*\)")
MAIN_GUARD = re.compile(r"^if\s+__name__\s*==\s*[\"']__main__[\"']\s*:", re.MULTILINE)
SCRIPTS_FOLDER = "scripts"
TEST_FILES = "test_*.py"

# HELPERS ---------------------------------------------------------------- #


def _text_of(path: Path) -> str:
    """Read a file as text, giving an empty text when it cannot be read."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return ""


def is_script(path: Path) -> bool:
    """Tell whether a code file is started on its own: a shell file, or a Python file with a main guard."""
    return path.suffix == ".sh" or MAIN_GUARD.search(_text_of(path)) is not None


def tests_of(module: Path, folder: Path) -> List[Path]:
    """List the test files, at any depth, in the folder of the module's `__tests__/` that mirrors a folder of the module."""
    return list((module / TESTS_FOLDER / folder.relative_to(module)).rglob(TEST_FILES))


def is_named_by_tests(module: Path, script: Path) -> bool:
    """Tell whether a test of the feature or the item that holds a script's `scripts/` folder is named for the script, or names it by its file name or its path in that folder, or imports it."""
    stem = re.escape(script.stem)
    pattern = re.compile(rf"(?<!\w){stem}\.(?:py|sh)\b|(?:from|import)\s+(?:[\w.]*\.)?{stem}\b|[\"']{SCRIPTS_FOLDER}/{stem}[\"']")
    holder = next(folder for folder in script.parents if folder.name == SCRIPTS_FOLDER).parent
    return any(test.name == f"test_{script.stem}.py" or pattern.search(_text_of(test)) for test in tests_of(module, holder))


def adapted_script(path: Path) -> Optional[Path]:
    """Give the shell script beside a Python script that only hands it to the runner of bash checks, when that script exists."""
    text = _text_of(path)
    target = BASH_ADAPTER_TARGET.search(text) if BASH_ADAPTER_IMPORT.search(text) else None
    found = path.with_name(target.group(1)) if target else None
    return found if found and found.is_file() else None


def is_proven(module: Path, script: Path) -> bool:
    """Tell whether tests prove a script, or the shell script that it only runs."""
    adapted = adapted_script(script)
    return is_named_by_tests(module, script) or (adapted is not None and is_named_by_tests(module, adapted))


# CORE - MISSING TESTS ---------------------------------------------------------------- #


def missing_test_findings(module: Path) -> List[Finding]:
    """Report each wiring folder of a brand that has no test, then each script of a `scripts/` folder that no test names."""
    code = list_text_files(module, CODE_SUFFIXES, with_tests=False)
    scripts = [path for path in code if SCRIPTS_FOLDER in path.relative_to(module).parts[:-1] and is_script(path)]
    return [
        Finding(AUDIT_NAME, relative_name(module, wiring), 0, f"the wiring for the brand {wiring.name} has no test")
        for wiring in brand_folders(module)
        if not tests_of(module, wiring)
    ] + [Finding(AUDIT_NAME, relative_name(module, path), 0, "no test of its feature or its item names the script") for path in scripts if not is_proven(module, path)]
