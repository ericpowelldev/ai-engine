"""content_links.py: list every place in the session's loaded modules that names a piece of content.

A content link is the name of one piece of content in a form that a script recognizes: `{{PROCEDURE:<name>}}` (a procedure, or an entry that a module turns into one), `{{INCLUDE:<file>#<heading>}}` (a document of the module, by its file), and the `see` field of a JSON document of `content/` (an entry). `scan_module` also finds the placeholders that name no content (`{{ENV:<name>}}`, `{{SCRIPT:<name>}}`, and `{{UTIL:<path>}}`), which the audit `references` resolves with the links. Only the texts of a module's `content/` and `procedures/` are read, its tests left out. A placeholder inside a code fence is literal text and is not found. The session is read from the places file of the wired folder given with `--wired`, else of the session's wired folder.

It prints one line for each place, as `<name>: <module>: <file>:<line>: <form>`, name by name in the order given, and nothing when no place names a name. An include is found by its file, or by its file with its heading. Exit 0, and 2 for no name or a session that cannot be read.

Usage: engine.py run <module path> links <name>...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Mapping, Optional, Sequence, Tuple

from baseline.contributions.procedures import PROCEDURE_REFERENCE, PROCEDURES_FOLDER_NAME
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.audits.inventory import list_audited_files, read_lines
from lib.documents.fences import fenced_line_indexes
from lib.files.python_file import load_python_file

AUDITS_FOLDER = Path(__file__).resolve().parents[1] / "audits"
audit_session = load_python_file(AUDITS_FOLDER / "audit_session.py", once=True)
module_folders = audit_session.module_folders
read_session = audit_session.read_session

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Reference:
    """One place in a module that names something: the form, the name, the module, the file inside the module, the line, and the heading of an include (empty for the other forms)."""

    form: str
    name: str
    module: str
    path: str
    line: int
    heading: str = ""


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "links"
CONTENT_FOLDER = "content"
SCANNED_FOLDERS = (CONTENT_FOLDER, PROCEDURES_FOLDER_NAME)
SCANNED_SUFFIXES = (".json", ".md")
FORM_ENV = "env"
FORM_INCLUDE = "include"
FORM_PROCEDURE = "procedure"
FORM_SCRIPT = "script"
FORM_SEE = "see"
FORM_UTIL = "util"
CONTENT_LINK_FORMS = (FORM_INCLUDE, FORM_PROCEDURE, FORM_SEE)
# The placeholders as a module that fills placeholders writes them.
ENV_PATTERN = re.compile(r"\{\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}\}")
INCLUDE_PATTERN = re.compile(r"\{\{INCLUDE:([^{}#\s]+)(?:#([^{}]+))?\}\}")
SCRIPT_PATTERN = re.compile(r"\{\{SCRIPT:([^{}\s]+)\}\}")
UTIL_PATTERN = re.compile(r"\{\{UTIL:([^{}\s]+)\}\}")
SEE_FIELD = re.compile(r'"see"\s*:\s*"([^"]+)"')
UNFENCED_FORMS: Tuple[Tuple[str, "re.Pattern[str]"], ...] = ((FORM_ENV, ENV_PATTERN), (FORM_PROCEDURE, PROCEDURE_REFERENCE), (FORM_SCRIPT, SCRIPT_PATTERN), (FORM_UTIL, UTIL_PATTERN))

# HELPERS ---------------------------------------------------------------- #


def placeholder_references(module: str, relative: str, lines: List[str]) -> List[Reference]:
    """Find the placeholders of one text, leaving out those inside a code fence."""
    fenced = fenced_line_indexes(lines)
    found: List[Reference] = []
    for index, line in enumerate(lines):
        if index in fenced:
            continue
        for form, pattern in UNFENCED_FORMS:
            found.extend(Reference(form, match.group(1), module, relative, index + 1) for match in pattern.finditer(line))
        found.extend(Reference(FORM_INCLUDE, match.group(1), module, relative, index + 1, match.group(2) or "") for match in INCLUDE_PATTERN.finditer(line))
    return found


def see_references(module: str, relative: str, lines: List[str]) -> List[Reference]:
    """Find the value of each `see` field of a JSON document."""
    return [Reference(FORM_SEE, match.group(1), module, relative, index + 1) for index, line in enumerate(lines) for match in SEE_FIELD.finditer(line)]


def scanned_files(folder: Path) -> List[Path]:
    """List the texts of a module's `content/` and `procedures/`, tests left out."""
    return [path for name in SCANNED_FOLDERS if (folder / name).is_dir() for path in list_audited_files(folder / name, SCANNED_SUFFIXES, skip_tests=True)]


def is_json_document(path: Path) -> bool:
    """Tell whether a file holds a JSON document, so that a field is read only from real data."""
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return True


def matches(reference: Reference, name: str) -> bool:
    """Tell whether a reference names a piece of content: an include names its file, so it matches with or without its heading."""
    return reference.name == name or (reference.form == FORM_INCLUDE and f"{reference.name}#{reference.heading}" == name)


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `links`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List every place that names a piece of content.")
    parser.add_argument("names", nargs="*", help="a name of a piece of content")
    return parser.parse_args(list(argv))


# CORE - SCANNING ---------------------------------------------------------------- #


def scan_module(folder: Path, module: str) -> List[Reference]:
    """Find every placeholder and content link of a module's texts, in path order."""
    found: List[Reference] = []
    for path in scanned_files(Path(folder)):
        relative = path.relative_to(folder).as_posix()
        lines = read_lines(path)
        found.extend(placeholder_references(module, relative, lines))
        if path.suffix == ".json" and relative.startswith(f"{CONTENT_FOLDER}/") and is_json_document(path):
            found.extend(see_references(module, relative, lines))
    return found


def links_to(references: Iterable[Reference], name: str) -> List[Reference]:
    """Pick the content links that name a piece of content."""
    return [reference for reference in references if reference.form in CONTENT_LINK_FORMS and matches(reference, name)]


def render_link(name: str, reference: Reference) -> str:
    """Render one place as a line: the name, the module, the file and line, and the form."""
    return f"{name}: {reference.module}: {reference.path}:{reference.line}: {reference.form}"


def find_links(modules: Sequence[Tuple[str, Path]], names: Sequence[str]) -> List[str]:
    """Give one line for each place in the modules that names one of the names, name by name."""
    scanned = [reference for module, folder in modules for reference in scan_module(folder, module)]
    return [render_link(name, reference) for name in names for reference in links_to(scanned, name)]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print one line for each place that names one of the names, or say why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    if not arguments.names:
        say(SCRIPT_NAME, "give at least one name")
        return USAGE_EXIT_CODE
    session, problem = read_session(os.environ if environ is None else environ)
    if session is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    lines = find_links(module_folders(session), arguments.names)
    if lines:
        print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
