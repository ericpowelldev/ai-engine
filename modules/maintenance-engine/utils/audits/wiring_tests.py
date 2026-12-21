"""The audit `wiring_tests`: each folder of a module's wiring for one brand that has no test in the module's `__tests__/wiring/<brand>/`, and each script of a module's `utils/` that no test in `__tests__/utils/<topic>/` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from lib.audits.findings import Finding
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
CODE_SUFFIXES = engine_files.CODE_SUFFIXES
TESTS_FOLDER = engine_files.TESTS_FOLDER
UTILS_FOLDER = engine_files.UTILS_FOLDER
WIRING_FOLDER = engine_files.WIRING_FOLDER
brand_folders = engine_files.brand_folders
list_engine_files = engine_files.list_engine_files
module_folders = engine_files.module_folders
relative_name = engine_files.relative_name
touches = engine_files.touches

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "wiring_tests"
MAIN_GUARD = re.compile(r"^if\s+__name__\s*==\s*[\"']__main__[\"']\s*:", re.MULTILINE)

# HELPERS ---------------------------------------------------------------- #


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


def brand_findings(root: Path, module: Path, limits: Sequence[Path]) -> List[Finding]:
    """Report each folder of a module's wiring for one brand that holds no test. The brand is the folder's name."""
    return [
        Finding(AUDIT_NAME, relative_name(root, folder), 0, f"the wiring for the brand {folder.name} has no test")
        for folder in brand_folders(module)
        if touches(folder, limits) and not has_test(module, folder.name)
    ]


def script_findings(root: Path, module: Path, limits: Sequence[Path]) -> List[Finding]:
    """Report each script of a topic of a module's utils (the layout audit reports one outside a topic) that no test in the module's `__tests__/utils/<topic>/` names."""
    utils = module / UTILS_FOLDER
    scripts = [path for path in list_engine_files(utils, CODE_SUFFIXES, limits=limits, with_tests=False) if path.parent != utils and is_script(path)]
    return [Finding(AUDIT_NAME, relative_name(root, path), 0, "no test of the script's topic names it") for path in scripts if not is_named_by_tests(module, path)]


# CORE - WIRING TESTS ---------------------------------------------------------------- #


def run(context: EngineContext) -> List[Finding]:
    """Report the missing tests of each module of the engine."""
    findings: List[Finding] = []
    for module in module_folders(context.root):
        if touches(module, context.limits):
            findings.extend(brand_findings(context.root, module, context.limits) + script_findings(context.root, module, context.limits))
    return findings
