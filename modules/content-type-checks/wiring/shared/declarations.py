"""The declaration of a check that the wiring writes into the wired folder for the check's runner: its path, its text, and its file patterns as regular expressions."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json

from lib.patterns.file_patterns import pattern_expression

# CONSTANTS ---------------------------------------------------------------- #

DECLARATION_PATH = "checks/{name}.json"

# CORE - DECLARATION ---------------------------------------------------------------- #


def declaration_path(name: str) -> str:
    """Give the path of a check's declaration inside a wired folder."""
    return DECLARATION_PATH.format(name=name)


def declaration_text(name: str, fields: dict, timeout_seconds: int) -> str:
    """Build the declaration of one check: its name, moment, answer on a finding, absolute script, file patterns as expressions, and time limit."""
    declaration = {
        "name": name,
        "moment": fields["when"],
        "on_finding": fields["on_finding"],
        "script": fields["script"],
        "patterns": [pattern_expression(pattern).pattern for pattern in fields.get("filetypes", [])],
        "timeout_seconds": timeout_seconds,
    }
    return json.dumps(declaration, indent=2) + "\n"
