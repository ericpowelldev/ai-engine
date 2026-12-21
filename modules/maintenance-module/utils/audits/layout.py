"""The audit `layout`: what breaks the form of a module: its `module.json`, its root, its `wiring/` folder, the tests of its `utils/` topics, the place of its tests and fixtures, its two documents, and its audit items."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import List, Optional

from baseline.creating.module import TEMPLATE_PARTS
from baseline.file_names import MODULE_FILE_NAME
from baseline.issues.issues import Issues
from baseline.modules.declaration import read_declaration
from baseline.modules.engine_version import read_engine_version
from lib.audits.findings import Finding
from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER, read_lines
from lib.audits.neutral_parts import WIRING_FOLDER
from lib.files.python_file import load_python_file
from lib.forms.audit_items import AUDIT_ITEMS_FILE, read_audit_items

audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
declared_object = audit_session.declared_object

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "layout"
DOCS_FOLDER = "docs"

# The sentence in quotes that the template's `README.md` gives for a module that has a `docs/` folder.
DOCS_LINE = re.compile(r'"(`docs/`[^"]*)"')
DECLARED_FIELDS =("content_types", "engine_version", "name", "options", "scripts")
KNOWN_ENTRIES = (FIXTURES_FOLDER, TESTS_FOLDER, "audit", "content", "docs", "MAINTENANCE.md", MODULE_FILE_NAME, "procedures", "README.md", "utils", WIRING_FOLDER)
MAINTENANCE_FILE = "MAINTENANCE.md"
README_FILE = "README.md"
REQUIRED_FILES = (MODULE_FILE_NAME, README_FILE, MAINTENANCE_FILE)
SECTION_MARK = "## "
SCRIPT_SUFFIXES = (".py", ".sh")
TEST_FILE_PATTERN = "test_*.py"
UTILS_FOLDER = "utils"

# HELPERS ---------------------------------------------------------------- #


def _is_skipped(name: str) -> bool:
    """Tell whether an entry is a cache or hidden, which no audit judges."""
    return name == CACHE_FOLDER or name.startswith(".")


def required_file_findings(folder: Path) -> List[Finding]:
    """Report each file that every module has and this one lacks."""
    return [Finding(AUDIT_NAME, name, 0, f"the module has no {name}") for name in REQUIRED_FILES if not (folder / name).is_file()]


def root_findings(folder: Path) -> List[Finding]:
    """Report each entry at the module's root that no module has."""
    return [
        Finding(AUDIT_NAME, entry.name, 0, "a module has no such file or folder at its root")
        for entry in sorted(folder.iterdir())
        if entry.name not in KNOWN_ENTRIES and not _is_skipped(entry.name)
    ]


def declaration_findings(folder: Path, context: AuditContext) -> List[Finding]:
    """Report each field of `module.json` that a module never has, and each problem the engine finds when it reads the declaration."""
    if not (folder / MODULE_FILE_NAME).is_file():
        return []
    findings = [
        Finding(AUDIT_NAME, MODULE_FILE_NAME, 0, f"a module has no field {field}")
        for field in sorted(declared_object(folder))
        if field not in DECLARED_FIELDS
    ]
    issues = Issues()
    try:
        read_declaration(folder, read_engine_version(str(context.engine_root)), issues)
    except ValueError as error:
        return findings + [Finding(AUDIT_NAME, MODULE_FILE_NAME, 0, f"the engine's version cannot be read: {error}")]
    return findings + [Finding(AUDIT_NAME, MODULE_FILE_NAME, 0, issue.message) for issue in issues]


def wiring_findings(folder: Path) -> List[Finding]:
    """Report each file directly in `wiring/`, which holds only folders, one for every brand and one for each brand."""
    wiring = folder / WIRING_FOLDER
    if not wiring.is_dir():
        return []
    return [
        Finding(AUDIT_NAME, f"{WIRING_FOLDER}/{entry.name}", 0, f"{WIRING_FOLDER}/ holds only folders")
        for entry in sorted(wiring.iterdir())
        if not entry.is_dir() and not _is_skipped(entry.name)
    ]


def holds_script(topic: Path) -> bool:
    """Tell whether a topic folder holds a script anywhere outside its tests."""
    return any(
        path.suffix in SCRIPT_SUFFIXES and TESTS_FOLDER not in path.relative_to(topic).parts and CACHE_FOLDER not in path.parts
        for path in topic.rglob("*")
        if path.is_file()
    )


def topic_findings(folder: Path) -> List[Finding]:
    """Report each file directly in `utils/`, which holds only topic folders, and each topic of `utils/` that holds a script and has no tests in the module's `__tests__/utils/<topic>/`."""
    utils = folder / UTILS_FOLDER
    if not utils.is_dir():
        return []
    stray = [
        Finding(AUDIT_NAME, f"{UTILS_FOLDER}/{entry.name}", 0, f"{UTILS_FOLDER}/ holds only topic folders")
        for entry in sorted(utils.iterdir())
        if not entry.is_dir() and not _is_skipped(entry.name)
    ]
    untested = [
        Finding(AUDIT_NAME, f"{UTILS_FOLDER}/{topic.name}", 0, f"the topic has scripts and no tests in {TESTS_FOLDER}/{UTILS_FOLDER}/{topic.name}")
        for topic in sorted(utils.iterdir())
        if topic.is_dir() and not _is_skipped(topic.name) and holds_script(topic) and not has_tests(folder, topic.name)
    ]
    return stray + untested


def has_tests(folder: Path, topic_name: str) -> bool:
    """Tell whether the module's `__tests__/utils/<topic>/` holds a test file."""
    tests = folder / TESTS_FOLDER / UTILS_FOLDER / topic_name
    return tests.is_dir() and any(tests.rglob(TEST_FILE_PATTERN))


def misplaced_findings(folder: Path) -> List[Finding]:
    """Report each `__tests__/` or `__fixtures__/` folder deeper than the module's root, and look inside neither it nor the root's `__fixtures__/`."""
    findings: List[Finding] = []
    for current, names, _files in os.walk(folder):
        here = Path(current)
        kept: List[str] = []
        for name in sorted(names):
            if _is_skipped(name):
                continue
            if name in (TESTS_FOLDER, FIXTURES_FOLDER) and here != folder:
                relative = (here / name).relative_to(folder).as_posix()
                findings.append(Finding(AUDIT_NAME, relative, 0, f"{name} belongs at the module's root, mirroring the module's folders"))
            elif not (name == FIXTURES_FOLDER and here == folder):
                kept.append(name)
        names[:] = kept
    return findings


def read_template(engine_root: Path, name: str) -> Optional[str]:
    """Read a file of the engine's module template, giving None when it cannot be read."""
    try:
        return engine_root.joinpath(*TEMPLATE_PARTS, name).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None


def document_findings(folder: Path, engine_root: Path) -> List[Finding]:
    """Report each heading of the template's `MAINTENANCE.md` that the module's lacks, and a `README.md` without the line that says `docs/` holds one document per concept when the module has a `docs/` folder."""
    findings: List[Finding] = []
    maintenance_template = read_template(engine_root, MAINTENANCE_FILE)
    readme_template = read_template(engine_root, README_FILE)
    if maintenance_template is None or readme_template is None:
        return [Finding(AUDIT_NAME, "", 0, f"the module template cannot be read from {engine_root.joinpath(*TEMPLATE_PARTS)}")]
    if (folder / MAINTENANCE_FILE).is_file():
        written = {line.strip() for line in read_lines(folder / MAINTENANCE_FILE)}
        findings += [
            Finding(AUDIT_NAME, MAINTENANCE_FILE, 0, f"the document lacks the heading {heading}")
            for heading in (line.strip() for line in maintenance_template.splitlines() if line.startswith(SECTION_MARK))
            if heading not in written
        ]
    docs_line = DOCS_LINE.search(readme_template)
    if docs_line and (folder / DOCS_FOLDER).is_dir() and (folder / README_FILE).is_file():
        if docs_line.group(1) not in "\n".join(read_lines(folder / README_FILE)):
            findings.append(Finding(AUDIT_NAME, README_FILE, 0, f"the module has a {DOCS_FOLDER}/ folder and the document lacks the line {docs_line.group(1)}"))
    return findings


def items_findings(folder: Path) -> List[Finding]:
    """Report each problem of the module's audit items."""
    _items, problems = read_audit_items(folder)
    return [Finding(AUDIT_NAME, AUDIT_ITEMS_FILE.as_posix(), 0, problem) for problem in problems]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Find what breaks the form of a module."""
    folder = context.target.folder
    return (
        required_file_findings(folder)
        + root_findings(folder)
        + declaration_findings(folder, context)
        + wiring_findings(folder)
        + topic_findings(folder)
        + misplaced_findings(folder)
        + document_findings(folder, context.engine_root)
        + items_findings(folder)
    )
