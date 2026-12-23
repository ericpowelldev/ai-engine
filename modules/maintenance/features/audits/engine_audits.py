"""The scripted audits that judge the engine only."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Dict, List

from baseline.file_names import LIB_FOLDER_NAME

from .audit_context import AuditContext
from .rules import library_users
from .rules.findings import Finding
from .rules.files import list_text_files
from .rules.python_code import PYTHON_SUFFIXES
from .shared_audits import Audit

# CORE - AUDITS ---------------------------------------------------------------- #


def find_library_users(context: AuditContext) -> List[Finding]:
    """Report each file of the library that no part of the engine or only one uses, and each that runs a job. The parts are the baseline and each of the engine's own modules."""
    files = list_text_files(context.engine_root / LIB_FOLDER_NAME, PYTHON_SUFFIXES, with_tests=False)
    return library_users.library_user_findings(files, context.engine_root, [context.baseline_folder, *context.stock_modules])


# The audits by name, in the order they run.
ENGINE_AUDITS: Dict[str, Audit] = {
    library_users.AUDIT_NAME: find_library_users,
}
