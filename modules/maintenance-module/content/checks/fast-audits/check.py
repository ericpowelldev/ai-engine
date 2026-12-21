"""check.py: run the quick scripted audits on the module of the file that was just written, and report the problems found in that file.

The written file is the check's variable `ENGINE_CHECK_FILE`. Exit 0 when the file has no problem or belongs to no module, and 2 with one line per problem otherwise.

Usage: check.py
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional

from lib.audits.findings import Finding, render_finding

AUDITS_FOLDER = str(Path(__file__).resolve().parents[3] / "utils" / "audits")
if AUDITS_FOLDER not in sys.path:
    sys.path.insert(0, AUDITS_FOLDER)

from audit_session import module_folder_of  # noqa: E402
from run_audits import find_findings  # noqa: E402

# CONSTANTS ---------------------------------------------------------------- #

FAST_AUDITS = ("brand_words", "layout", "references", "repeated_lines", "work_markers")
FILE_VARIABLE = "ENGINE_CHECK_FILE"
FINDING_EXIT_CODE = 2

# HELPERS ---------------------------------------------------------------- #


def findings_about(findings: List[Finding], relative: str) -> List[Finding]:
    """Keep the findings whose place is the given file."""
    return [finding for finding in findings if finding.path == relative]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(environ: Optional[Mapping[str, str]] = None) -> int:
    """Report the quick audits' problems in the written file, giving the finding code when there are any."""
    environ = os.environ if environ is None else environ
    written = environ.get(FILE_VARIABLE, "")
    if not written:
        return 0
    file = Path(written).resolve()
    module = module_folder_of(file)
    if module is None:
        return 0
    findings, _problem = find_findings(str(module), FAST_AUDITS, environ)
    found = findings_about(findings or [], file.relative_to(module).as_posix())
    if not found:
        return 0
    print(f"The quick audits found problems in {file.name}. Fix them before going on:", file=sys.stderr)
    print("\n".join(render_finding(finding) for finding in found), file=sys.stderr)
    return FINDING_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
