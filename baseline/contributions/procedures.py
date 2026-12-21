"""Procedures: the documents in each loaded module's `procedures/` folder, a later module winning by name, the procedures that modules hand, and the `{{PROCEDURE:<name>}}` names that a text states."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

from baseline.issues.issues import Issues
from baseline.profiles.resolve import LoadedModule
from lib.documents.documents import read_document
from lib.forms.procedure import (
    BRAND_KEYS_FIELD,
    INPUT_FIELD,
    PROCEDURE,
    STARTED_BY_BOTH,
    procedure_fields_problem,
    procedure_problem,
)

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Procedure:
    """One procedure: its name, the entry name of the module that brings it, its description, who may start it, its body, its input or None, and its groups of keys per brand, each read only by that brand's wiring."""

    name: str
    module: str
    description: str
    started_by: str
    body: str
    input: Optional[str] = None
    brand_keys: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)


# CONSTANTS ---------------------------------------------------------------- #

PROCEDURES_FOLDER_NAME = "procedures"
DOCUMENT_SUFFIX = ".md"

# Who may start a procedure whose document does not say.
DEFAULT_STARTED_BY = STARTED_BY_BOTH

PROCEDURE_REFERENCE = re.compile(r"\{\{PROCEDURE:([^{}\s]+)\}\}")

# HELPERS ---------------------------------------------------------------- #


def _documents(module: LoadedModule, issues: Issues) -> List[Path]:
    """List the markdown documents of a module's `procedures/` folder in name order, reporting each other item."""
    folder = Path(module.folder) / PROCEDURES_FOLDER_NAME
    if not folder.is_dir():
        return []
    documents = []
    for item in sorted(folder.iterdir(), key=lambda path: path.name):
        if item.name.startswith("."):
            continue
        if item.is_file() and item.suffix == DOCUMENT_SUFFIX:
            documents.append(item)
        else:
            issues.add(f"module {module.name} {PROCEDURES_FOLDER_NAME}/{item.name}", f"is no {DOCUMENT_SUFFIX} document, so it is ignored")
    return documents


def _procedure_of(name: str, module: str, value: dict) -> Procedure:
    """Build a procedure from a value in the form of a handed procedure, with a copy of its groups of keys per brand."""
    return Procedure(
        name,
        module,
        value["description"],
        value["started_by"],
        value["body"],
        value.get(INPUT_FIELD),
        copy.deepcopy(value.get(BRAND_KEYS_FIELD, {})),
    )


def _read_procedure(module: LoadedModule, path: Path, issues: Issues) -> Optional[Procedure]:
    """Read one procedure document, whose frontmatter states the fields of a handed procedure but its body, or report why it is left out."""
    source = f"module {module.name} {PROCEDURES_FOLDER_NAME}/{path.name}"
    group, body, problem = read_document(path)
    if not problem and group is None:
        problem = "has no frontmatter"
    value = dict(group or {}, body=body)
    value.setdefault("started_by", DEFAULT_STARTED_BY)
    problem = problem or procedure_fields_problem(value)
    if problem:
        issues.add(source, problem)
        return None
    name = path.stem
    stated = value.get("name", name)
    if stated != name:
        issues.add(source, f"the name {stated} differs from the file's name, so the procedure is named {name}")
    return _procedure_of(name, module.name, value)


# CORE - PROCEDURE GATHERING ---------------------------------------------------------------- #


def gather_procedures(modules: Iterable[LoadedModule], issues: Issues) -> Dict[str, Procedure]:
    """Gather the procedures of the loaded modules in load order, a later module's procedure replacing one of the same name and taking its place."""
    procedures: Dict[str, Procedure] = {}
    for module in modules:
        for path in _documents(module, issues):
            procedure = _read_procedure(module, path, issues)
            if procedure is not None:
                procedures.pop(procedure.name, None)
                procedures[procedure.name] = procedure
    return procedures


def read_handed_procedure(module: str, handed: Any, issues: Issues) -> Optional[Procedure]:
    """Read one value handed under `procedure` into a procedure of the module that handed it, or report what is wrong with it."""
    problem = procedure_problem(handed)
    if problem:
        issues.add(f"module {module}", f"a handed {PROCEDURE} is not used: {problem}")
        return None
    return _procedure_of(handed["name"], module, handed)


def procedure_names_in(text: str) -> List[str]:
    """List the procedure names that a text states as `{{PROCEDURE:<name>}}`, each once, in the order they first appear."""
    return list(dict.fromkeys(PROCEDURE_REFERENCE.findall(text)))


def check_procedure_names(text: str, procedures: Mapping[str, Procedure], source: str, issues: Issues) -> None:
    """Warn about each procedure name that a text states and no loaded module brings."""
    for name in procedure_names_in(text):
        if name not in procedures:
            issues.add(source, f"names the procedure {name}, which no loaded module brings")
