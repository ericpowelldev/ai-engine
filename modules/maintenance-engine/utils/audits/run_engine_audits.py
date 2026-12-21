"""run_engine_audits.py: run the scripted audits of the engine outside `modules/` and print one line per finding, and nothing when it is clean. The audit covers the engine outside `modules/`: each stock module is audited by the module audit, which judges a module against the engine.

`--root` names the engine's folder, else the engine's root that the session's variable names, else the engine that runs the script. With no `--audit`, every audit runs, `personal_data` and `machine_paths` among them, and nothing turns either off. `--audit` runs only the audits it names, and can be repeated. `--path` limits the audits to the files and folders given. Each line is `<audit>: <file>:<line>: <message>`. Exit 0 whatever the findings, and 2 for an unknown audit, a root that is no folder, or a path that does not exist.

Usage: engine.py run <module path> audits [--root <engine folder>] [--audit <name>]... [--path <file or folder>]...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import script_engine_root
from lib.audits.findings import Finding, render_finding
from lib.audits.machine_paths import host_values
from lib.files.python_file import load_python_file

brand_words = load_python_file(Path(__file__).resolve().parent / "brand_words.py", once=True)
code_form = load_python_file(Path(__file__).resolve().parent / "code_form.py", once=True)
dead_code = load_python_file(Path(__file__).resolve().parent / "dead_code.py", once=True)
file_name_literals = load_python_file(Path(__file__).resolve().parent / "file_name_literals.py", once=True)
machine_paths = load_python_file(Path(__file__).resolve().parent / "machine_paths.py", once=True)
markdown_fences = load_python_file(Path(__file__).resolve().parent / "markdown_fences.py", once=True)
named_paths = load_python_file(Path(__file__).resolve().parent / "named_paths.py", once=True)
outside_places = load_python_file(Path(__file__).resolve().parent / "outside_places.py", once=True)
personal_data = load_python_file(Path(__file__).resolve().parent / "personal_data.py", once=True)
python_commands = load_python_file(Path(__file__).resolve().parent / "python_commands.py", once=True)
repeated_functions = load_python_file(Path(__file__).resolve().parent / "repeated_functions.py", once=True)
repeated_lines = load_python_file(Path(__file__).resolve().parent / "repeated_lines.py", once=True)
writing = load_python_file(Path(__file__).resolve().parent / "writing.py", once=True)
engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "audits"
AUDITS = {
    audit.AUDIT_NAME: audit
    for audit in (
        brand_words,
        code_form,
        dead_code,
        file_name_literals,
        machine_paths,
        markdown_fences,
        named_paths,
        outside_places,
        personal_data,
        python_commands,
        repeated_functions,
        repeated_lines,
        writing,
    )
}

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Run the scripted audits of the engine.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--audit", action="append", default=[], help="run only this audit (repeatable)")
    parser.add_argument("--path", action="append", default=[], help="limit the audits to this file or folder (repeatable)")
    return parser.parse_args(list(argv))


def audits_to_run(named: Sequence[str]) -> List[str]:
    """Give the audits to run in their order: the ones named, or else every audit."""
    return [name for name in AUDITS if not named or name in named]


def usage_problem(named: Sequence[str], root: Path, limits: Sequence[Path]) -> str:
    """Give what is wrong with the arguments, or an empty text when they are usable."""
    unknown = [name for name in named if name not in AUDITS]
    if unknown:
        return f"unknown audit {', '.join(unknown)}, the audits are {', '.join(AUDITS)}"
    if not root.is_dir():
        return f"{root} is not a folder"
    missing = [str(path) for path in limits if not path.exists()]
    return f"no such file or folder: {', '.join(missing)}" if missing else ""


# CORE - AUDIT RUN ---------------------------------------------------------------- #


def run_audit(name: str, context: EngineContext) -> List[Finding]:
    """Run one audit, turning an exception of it into a finding so that the other audits still run."""
    try:
        return AUDITS[name].run(context)
    except Exception as error:  # an audit that breaks is a finding, never the end of the run
        return [Finding(name, "", 0, f"the audit failed: {type(error).__name__}: {error}")]


def collect_findings(context: EngineContext, named: Sequence[str] = ()) -> List[Finding]:
    """Run the audits named, or every audit, on the context, giving their findings in order."""
    return [finding for name in audits_to_run(named) for finding in run_audit(name, context)]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the audits on the engine and print the findings."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    root = Path(script_engine_root(os.environ if environ is None else environ, arguments.root)).resolve()
    limits = tuple(Path(path).resolve() for path in arguments.path)
    problem = usage_problem(arguments.audit, root, limits)
    if problem:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    context = EngineContext(root, limits, tuple(host_values(socket.gethostname())))
    lines = [render_finding(finding) for finding in collect_findings(context, arguments.audit)]
    if lines:
        print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
