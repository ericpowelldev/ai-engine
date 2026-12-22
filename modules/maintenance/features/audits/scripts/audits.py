"""audits.py: run the scripted audits of a module, or of the engine outside its `modules/`, and print one line for each finding, as `<audit>: <file>:<line>: <what it found>`, and nothing when there is none.

`<folder>` holds the `module.json` of a module, or the `version.json` of an engine. With no folder, the engine is audited: the one of `--root`, else the session's, else the one that runs the script. A module is judged against that same engine.

With no `--audit`, every audit of that kind runs that the option `audits.scripted_audits` does not turn off, and on an engine `machine_paths` and `personal_data` always. An audit that `--audit` names runs, turned off or not. `--path` keeps only the findings about a file, or the files of a folder, and every finding that names no file. `--out` writes the lines whole to a file and prints nothing. An audit that breaks, or that needs a session that cannot be read, is a finding, and the others still run. Exit 0 whatever the findings, and 2 for a folder that is neither, a root that is no folder, an unknown audit, a path that does not exist, or an unusable time limit.

Usage: engine.py run <module path> audits [<folder>] [--root <engine folder>] [--audit <name>]... [--path <file or folder>]... [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from lib.audits.findings import render_finding
from lib.files.files import write_whole

from ..runner import find_findings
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
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the audits and print or write the findings."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    findings, problem = find_findings(arguments.folder, arguments.audit, os.environ if environ is None else environ, root=arguments.root, limits=arguments.path)
    if findings is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    text = "".join(f"{render_finding(finding)}\n" for finding in findings)
    if arguments.out:
        write_whole(Path(arguments.out), text)
    else:
        sys.stdout.write(text)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
