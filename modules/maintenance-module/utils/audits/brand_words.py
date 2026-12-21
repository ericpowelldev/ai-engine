"""The audit `brand_words`: a word of one brand in a neutral part of the module. The brands are the folders of `wiring/` of the audited module and of every module the session loads, read as names only."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List

from lib.audits.brand_words import neutral_brand_words
from lib.audits.findings import Finding
from lib.audits.neutral_parts import brands_of

from audit_context import AuditContext
from audit_session import module_folders

# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "brand_words"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def run(context: AuditContext) -> List[Finding]:
    """Report each line of a neutral part of the module, tests and fixtures left out, that names a brand."""
    folder = context.target.folder
    brands = brands_of([folder, *(module_folder for _name, module_folder in module_folders(context.session))])
    return [
        Finding(AUDIT_NAME, found.path.relative_to(folder).as_posix(), found.line, f"the word {found.brand} names a brand, in a part of the module that names none")
        for found in neutral_brand_words(folder, brands)
    ]
