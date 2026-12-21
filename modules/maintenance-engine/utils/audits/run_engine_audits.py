"""run_engine_audits.py: run the scripted audits of the engine and print one line per finding, and nothing when the engine is clean.

`--root` names the engine's folder, else the engine's root that the session's variable names, else the engine that runs the script. With no `--audit`, every audit runs, `personal_data` and `machine_paths` among them, and nothing turns either off. `--audit` runs only the audits it names, and can be repeated. `--path` limits the audits to the files and folders given. Each line is `<audit>: <file>:<line>: <message>`. Exit 0 whatever the findings, and 2 for an unknown audit, a root that is no folder, or a path that does not exist.

Usage: run.sh run <entry name> audits [--root <engine folder>] [--audit <name>]... [--path <file or folder>]...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.audits.findings import Finding, render_finding
from lib.files.python_file import load_python_file

brand_words = load_python_file(Path(__file__).resolve().parent / "brand_words.py", once=True)
code_form = load_python_file(Path(__file__).resolve().parent / "code_form.py", once=True)
dead_code = load_python_file(Path(__file__).resolve().parent / "dead_code.py", once=True)
generated_documents = load_python_file(Path(__file__).resolve().parent / "generated_documents.py", once=True)
machine_paths = load_python_file(Path(__file__).resolve().parent / "machine_paths.py", once=True)
markdown_fences = load_python_file(Path(__file__).resolve().parent / "markdown_fences.py", once=True)
module_form = load_python_file(Path(__file__).resolve().parent / "module_form.py", once=True)
personal_data = load_python_file(Path(__file__).resolve().parent / "personal_data.py", once=True)
python_commands = load_python_file(Path(__file__).resolve().parent / "python_commands.py", once=True)
wiring_tests = load_python_file(Path(__file__).resolve().parent / "wiring_tests.py", once=True)
writing = load_python_file(Path(__file__).resolve().parent / "writing.py", once=True)
engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "audits"
AUDITS = {
    audit.AUDIT_NAME: audit
    for audit in (brand_words, code_form, dead_code, generated_documents, machine_paths, markdown_fences, module_form, personal_data, python_commands, wiring_tests, writing)
}

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Run the scripted audits of the engine.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--audit", action="append", default=[], help="run only this audit (repeatable)")
    parser.add_argument("--path", action="append", default=[], help="limit the audits to this file or folder (repeatable)")
    return parser.parse_args(argv)


def audited_root(given: Optional[str], environ: Mapping[str, str]) -> Path:
    """Give the engine to audit: the one given, else the session's engine root, else the engine that runs the script."""
    return Path(given or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT)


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
    arguments = parse_arguments(argv)
    root = audited_root(arguments.root, os.environ if environ is None else environ).resolve()
    limits = tuple(Path(path).resolve() for path in arguments.path)
    problem = usage_problem(arguments.audit, root, limits)
    if problem:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    context = EngineContext(root, limits, tuple(machine_paths.host_values(socket.gethostname())))
    lines = [render_finding(finding) for finding in collect_findings(context, arguments.audit)]
    if lines:
        print("\n".join(lines))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
