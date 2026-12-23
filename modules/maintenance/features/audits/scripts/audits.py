"""audits.py: run the scripted audits of a module, or of the engine without its modules, and print one line for each finding, as `<audit>: <file>:<line>: <what it found>`, and nothing when there is none.

`<folder>` holds the `module.json` of a module, or the `version.json` of an engine. With no folder, the engine is audited: the one of `--root`, else the session's, else the one that runs the script. A module is judged against that same engine.

With no `--audit`, every audit of that kind runs that the option `audits.scripted_audits` does not turn off, and on an engine `machine_paths` and `personal_data` always. An audit that `--audit` names runs, turned off or not. `--path` keeps only the findings about a file, or the files of a folder, and every finding that names no file. `--out` writes the lines whole to a file and prints nothing there. An audit that breaks, or that needs a session that cannot be read, is a finding, and the others still run. Exit 0 whatever the findings, and 2 for a folder that is neither, a root that is no folder, an unknown audit, a path that does not exist, or an unusable time limit.

A finding that an entry of the target's `audit/exceptions.json` covers is left out. When the reason of that entry starts with `Open:`, the line stays, with the reason after it. `--with-exceptions` prints every covered finding that way. How many findings are covered, and which audit did not run, goes to standard error.

Usage: engine.py run <module path> audits [<folder>] [--root <engine folder>] [--audit <name>]... [--path <file or folder>]... [--with-exceptions] [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from lib.files.files import write_whole
from lib.forms.audit_exceptions import AUDIT_EXCEPTIONS_FILE

from ..rules.findings import render_finding
from ..runner import AuditRun, run_audits
from ..target import add_target_arguments

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "audits"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Run the scripted audits of a module or of the engine.")
    add_target_arguments(parser)
    parser.add_argument("--audit", action="append", default=[], help="run only this audit (repeatable)")
    parser.add_argument("--path", action="append", default=[], help="keep only the findings about this file or folder, and those that name no file (repeatable)")
    parser.add_argument("--out", help="write the findings to this file and print nothing")
    parser.add_argument("--with-exceptions", action="store_true", help="also give each finding that an exception covers, with its reason")
    return parser.parse_args(list(argv))


def finding_lines(run: AuditRun, with_exceptions: bool) -> List[str]:
    """Give the lines of a run: each finding, then each covered one that is open, or with `with_exceptions` every covered one, with its reason."""
    shown = [covered for covered in run.covered if with_exceptions or covered.is_open]
    return [render_finding(finding) for finding in run.findings] + [f"{render_finding(covered.finding)} [{covered.reason}]" for covered in shown]


def covered_note(run: AuditRun) -> str:
    """Say how many findings the exceptions cover, and how many of those are open."""
    still_open = sum(covered.is_open for covered in run.covered)
    return f"{len(run.covered)} findings are covered by {AUDIT_EXCEPTIONS_FILE.as_posix()}, {still_open} of them open"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the audits, print or write the findings, and say on standard error what was left out."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    run, problem = run_audits(arguments.folder, arguments.audit, os.environ if environ is None else environ, root=arguments.root, limits=arguments.path)
    if run is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    text = "".join(f"{line}\n" for line in finding_lines(run, arguments.with_exceptions))
    if arguments.out:
        write_whole(Path(arguments.out), text)
    else:
        sys.stdout.write(text)
    for note in (*run.notes, *([covered_note(run)] if run.covered else [])):
        say(SCRIPT_NAME, note)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
