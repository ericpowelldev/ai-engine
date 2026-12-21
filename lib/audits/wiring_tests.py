"""The audit `wiring_tests`: each folder of a module's wiring for one brand that has no test in the module's `__tests__/wiring/<brand>/`, and each script of a module's `utils/` that no test in `__tests__/utils/<topic>/` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from lib.audits.findings import Finding
from lib.audits.inventory import CACHE_FOLDER, CODE_SUFFIXES, TESTS_FOLDER, list_text_files, relative_name
from lib.audits.neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "wiring_tests"
MAIN_GUARD = re.compile(r"^if\s+__name__\s*==\s*[\"']__main__[\"']\s*:", re.MULTILINE)
UTILS_FOLDER = "utils"

# HELPERS ---------------------------------------------------------------- #


def brand_folders(module: Path) -> List[Path]:
    """List the folders of a module's `wiring/` for one brand each, in name order: every folder but the shared one, caches, and hidden folders."""
    wiring = Path(module) / WIRING_FOLDER
    if not wiring.is_dir():
        return []
    return sorted(path for path in wiring.iterdir() if path.is_dir() and path.name not in (SHARED_WIRING_FOLDER, CACHE_FOLDER) and not path.name.startswith("."))


def has_test(module: Path, brand: str) -> bool:
    """Tell whether the module's `__tests__/wiring/<brand>/` holds a test file at any depth."""
    return any((module / TESTS_FOLDER / WIRING_FOLDER / brand).rglob("test_*.py"))


def is_script(path: Path) -> bool:
    """Tell whether a code file of a module's utils is started on its own: a shell file, or a Python file with a main guard."""
    if path.suffix == ".sh":
        return True
    try:
        return MAIN_GUARD.search(path.read_text(encoding="utf-8")) is not None
    except (OSError, ValueError):
        return False


def topic_of(module: Path, script: Path) -> str:
    """Give the name of the topic of `utils/` that holds a script."""
    return script.relative_to(module / UTILS_FOLDER).parts[0]


def is_named_by_tests(module: Path, script: Path) -> bool:
    """Tell whether a test file in the module's `__tests__/utils/<topic>/` names the script by its file name or imports it."""
    stem = re.escape(script.stem)
    pattern = re.compile(rf"(?<![\w]){stem}\.(?:py|sh)\b|(?:from|import)\s+(?:[\w.]*\.)?{stem}\b")
    for test in (module / TESTS_FOLDER / UTILS_FOLDER / topic_of(module, script)).rglob("test_*.py"):
        try:
            if pattern.search(test.read_text(encoding="utf-8")):
                return True
        except (OSError, ValueError):
            continue
    return False


def brand_findings(module: Path, folder: Path) -> List[Finding]:
    """Report each folder of a module's wiring for one brand that holds no test. The brand is the folder's name."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, wiring), 0, f"the wiring for the brand {wiring.name} has no test")
        for wiring in brand_folders(module)
        if not has_test(module, wiring.name)
    ]


def script_findings(module: Path, folder: Path) -> List[Finding]:
    """Report each script of a topic of a module's utils (the layout audit reports one outside a topic) that no test in the module's `__tests__/utils/<topic>/` names."""
    utils = module / UTILS_FOLDER
    scripts = [path for path in list_text_files(utils, CODE_SUFFIXES, with_tests=False) if path.parent != utils and is_script(path)]
    return [Finding(AUDIT_NAME, relative_name(folder, path), 0, "no test of the script's topic names it") for path in scripts if not is_named_by_tests(module, path)]


# CORE - WIRING TESTS ---------------------------------------------------------------- #


def wiring_test_findings(module: Path, folder: Path) -> List[Finding]:
    """Report the missing tests of a module, with each path relative to the folder."""
    return brand_findings(module, folder) + script_findings(module, folder)
