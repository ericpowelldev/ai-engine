"""The audit `options_table`: a README whose generated table of options differs from the defaults of `module.json`. A README without the table's marker lines has no table to judge."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List

from lib.audits.findings import Finding
from lib.options.options_table import START_LINE, OptionsTableError, replace_options_table

from audit_context import AuditContext
from audit_session import declared_object

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "options_table"
README_NAME = "README.md"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Compare the README's generated table with the table of the declared defaults."""
    readme_path = context.target.folder / README_NAME
    try:
        readme = readme_path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    if START_LINE not in readme.split("\n"):
        return []
    options = declared_object(context.target.folder).get("options")
    try:
        current = replace_options_table(readme, options if isinstance(options, dict) else {})
    except OptionsTableError as error:
        return [Finding(AUDIT_NAME, README_NAME, 0, f"the table cannot be checked: {error}")]
    return [] if current == readme else [Finding(AUDIT_NAME, README_NAME, 0, "the generated table of options differs from the defaults of module.json")]
