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

from baseline.features.entry.script_session import script_engine_root
from baseline.features.modules.module_code import import_module_file
from lib.runs.bash_check import FILE_VARIABLE, FINDING_CODE

# A check's script starts outside its module's package, so it imports the module's code by path.
FEATURE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits"
files = import_module_file(FEATURE_FOLDER / "rules" / "files.py")
findings_form = import_module_file(FEATURE_FOLDER / "rules" / "findings.py")
runner = import_module_file(FEATURE_FOLDER / "runner.py")
target = import_module_file(FEATURE_FOLDER / "target.py")

# CONSTANTS ---------------------------------------------------------------- #

FAST_AUDITS = (
    "brand_words",
    "engine_words",
    "import_layers",
    "layout",
    "loads_by_path",
    "module_names",
    "references",
    "repeated_lines",
    "restated_defaults",
    "session_exits",
    "swallowed_errors",
    "weak_tests",
    "work_markers",
)
# The quick audits that run only on a module inside the engine.
ENGINE_AUDITS_ONLY = ("engine_words",)

# HELPERS ---------------------------------------------------------------- #


def quick_audits(module: Path, environ: Mapping[str, str]) -> List[str]:
    """Give the quick audits that judge a module."""
    is_inside = target.is_in_engine(module, Path(script_engine_root(environ, None)))
    return [name for name in FAST_AUDITS if is_inside or name not in ENGINE_AUDITS_ONLY]


def findings_about(findings: List[findings_form.Finding], relative: str) -> List[findings_form.Finding]:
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
    module = files.module_of(file)
    if module is None:
        return 0
    run, _problem = runner.run_audits(str(module), quick_audits(module, environ), environ)
    found = findings_about(run.findings if run is not None else [], file.relative_to(module).as_posix())
    if not found:
        return 0
    print(f"The quick audits found problems in {file.name}. Fix them before going on:", file=sys.stderr)
    print("\n".join(findings_form.render_finding(finding) for finding in found), file=sys.stderr)
    return FINDING_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
