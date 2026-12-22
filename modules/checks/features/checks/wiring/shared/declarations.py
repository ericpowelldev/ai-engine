"""The declaration of the checks of one event and matcher that the wiring writes into the wired folder for their runner: its path and its text, with the file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from typing import Iterable, Sequence, Tuple

from baseline.file_names import WIRED_ENGINE_FOLDER_NAME
from lib.documents.routing import FILETYPES_KEY
from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

DECLARATION_PATH = WIRED_ENGINE_FOLDER_NAME + "/checks/{name}.json"
# Joins the values of `when` in the name of a declaration whose checks run at one event of a brand.
WHEN_SEPARATOR = "-"

# HELPERS ---------------------------------------------------------------- #


def declared_check(name: str, fields: dict) -> dict:
    """Give what a declaration holds of one check: its name, when, answer on a finding, absolute script, and file patterns as expressions."""
    return {
        "name": name,
        "when": fields["when"],
        "on_finding": fields["on_finding"],
        "script": fields["script"],
        "patterns": [pattern_expression(pattern).pattern for pattern in fields.get(FILETYPES_KEY, [])],
    }


# CORE - DECLARATION ---------------------------------------------------------------- #


def declaration_path(whens: Iterable[str]) -> str:
    """Give the path inside a wired folder of the declaration of the checks of the given values of `when`."""
    return DECLARATION_PATH.format(name=WHEN_SEPARATOR.join(sorted(set(whens))))


def declaration_text(checks: Sequence[Tuple[str, dict]], timeout_seconds: int) -> str:
    """Build the declaration of the checks of one event and matcher, each given as its name and fields, with the time limit of each."""
    declaration = {"timeout_seconds": timeout_seconds, "checks": [declared_check(name, fields) for name, fields in checks]}
    return json.dumps(declaration, indent=2) + "\n"
