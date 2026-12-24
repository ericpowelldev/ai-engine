"""The declaration of the checks of one event and matcher that the wiring writes into the wired folder for their runner: its path, its settings, and its text, with the file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Iterable, Sequence, Tuple

from baseline.file_names import WIRED_ENGINE_FOLDER_NAME
from lib.documents.routing import FILETYPES_KEY
from lib.patterns.file_patterns import pattern_expression

from ...check_run import RunSettings
from ...facts import NEEDS_FIELD
from ...outcomes import ON_FINDING_CORRECTS

# CONSTANTS ---------------------------------------------------------------- #

DECLARATION_PATH = WIRED_ENGINE_FOLDER_NAME + "/checks/{name}.json"
# Joins the values of `when` in the name of a declaration whose checks run at one event of a brand.
WHEN_SEPARATOR = "-"

# HELPERS ---------------------------------------------------------------- #


def declared_check(name: str, fields: dict) -> dict:
    """Give what a declaration holds of one check: its name, when, answer on a finding, absolute script, file patterns as expressions, and the facts that it needs."""
    return {
        "name": name,
        "when": fields["when"],
        "on_finding": fields["on_finding"],
        "script": fields["script"],
        "patterns": [pattern_expression(pattern).pattern for pattern in fields.get(FILETYPES_KEY, [])],
        NEEDS_FIELD: list(fields.get(NEEDS_FIELD, [])),
    }


# CORE - DECLARATION ---------------------------------------------------------------- #


def declaration_path(whens: Iterable[str]) -> str:
    """Give the path inside a wired folder of the declaration of the checks of the given values of `when`."""
    return DECLARATION_PATH.format(name=WHEN_SEPARATOR.join(sorted(set(whens))))


def declaration_text(checks: Sequence[Tuple[str, dict]], settings: RunSettings) -> str:
    """Build the declaration of the checks of one event and matcher, each given as its name and fields, with the settings of their run."""
    declaration = {**asdict(settings), "checks": [declared_check(name, fields) for name, fields in checks]}
    return json.dumps(declaration, indent=2) + "\n"


def script_rounds(on_findings: Sequence[str]) -> int:
    """Count the time limits that the scripts of one event can take one after another, from what each check does on a finding: one for each correction, and one for all the others together."""
    corrections = sum(on_finding == ON_FINDING_CORRECTS for on_finding in on_findings)
    return corrections + (corrections < len(on_findings))
