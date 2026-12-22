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

from baseline.features.modules.module_code import import_module_file
from lib.audits.findings import Finding, render_finding
from lib.runs.bash_check import FILE_VARIABLE, FINDING_CODE

# A check's script starts outside its module's package, so it imports the module's code by path.
FEATURE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits"
runner = import_module_file(FEATURE_FOLDER / "runner.py")
target = import_module_file(FEATURE_FOLDER / "target.py")

# CONSTANTS ---------------------------------------------------------------- #

FAST_AUDITS = ("brand_words", "layout", "references", "repeated_lines", "work_markers")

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
    module = target.module_folder_of(file)
    if module is None:
        return 0
    findings, _problem = runner.find_findings(str(module), FAST_AUDITS, environ)
    found = findings_about(findings or [], file.relative_to(module).as_posix())
    if not found:
        return 0
    print(f"The quick audits found problems in {file.name}. Fix them before going on:", file=sys.stderr)
    print("\n".join(render_finding(finding) for finding in found), file=sys.stderr)
    return FINDING_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
