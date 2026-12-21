"""run_audits.py: run the scripted audits of one module and print one line per finding, and nothing when the module is clean.

`<module>` is a folder that holds a `module.json`. The session is read from the places file of the session's wired folder. The audits that need the session's profile each give one finding when it cannot be read. With no `--audit`, every audit runs that the option `scripted_audits` does not turn off (a name it does not list is on). `--audit` runs only the audits it names, turned off or not. `--out` writes the lines to the file, whole, and prints nothing. An audit that breaks becomes a finding, and the others still run. Exit 0 whatever the findings, and 2 for an unknown module or audit.

Usage: engine.py run <module path> audits <module folder> [--audit <name>]... [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import socket
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.audits.findings import Finding, render_finding
from lib.audits.machine_paths import host_values
from lib.files.files import write_whole
from lib.files.python_file import load_python_file
from lib.options.number_checks import is_count

brand_words = load_python_file(Path(__file__).resolve().parent / "brand_words.py", once=True)
code_form = load_python_file(Path(__file__).resolve().parent / "code_form.py", once=True)
dead_code = load_python_file(Path(__file__).resolve().parent / "dead_code.py", once=True)
file_name_literals = load_python_file(Path(__file__).resolve().parent / "file_name_literals.py", once=True)
layout = load_python_file(Path(__file__).resolve().parent / "layout.py", once=True)
machine_paths = load_python_file(Path(__file__).resolve().parent / "machine_paths.py", once=True)
markdown_fences = load_python_file(Path(__file__).resolve().parent / "markdown_fences.py", once=True)
module_imports = load_python_file(Path(__file__).resolve().parent / "module_imports.py", once=True)
name_clashes = load_python_file(Path(__file__).resolve().parent / "name_clashes.py", once=True)
named_paths = load_python_file(Path(__file__).resolve().parent / "named_paths.py", once=True)
options_table = load_python_file(Path(__file__).resolve().parent / "options_table.py", once=True)
outside_places = load_python_file(Path(__file__).resolve().parent / "outside_places.py", once=True)
personal_data = load_python_file(Path(__file__).resolve().parent / "personal_data.py", once=True)
python_commands = load_python_file(Path(__file__).resolve().parent / "python_commands.py", once=True)
references = load_python_file(Path(__file__).resolve().parent / "references.py", once=True)
repeated_functions = load_python_file(Path(__file__).resolve().parent / "repeated_functions.py", once=True)
repeated_lines = load_python_file(Path(__file__).resolve().parent / "repeated_lines.py", once=True)
tests = load_python_file(Path(__file__).resolve().parent / "tests.py", once=True)
unused_options = load_python_file(Path(__file__).resolve().parent / "unused_options.py", once=True)
validity = load_python_file(Path(__file__).resolve().parent / "validity.py", once=True)
wiring_tests = load_python_file(Path(__file__).resolve().parent / "wiring_tests.py", once=True)
work_markers = load_python_file(Path(__file__).resolve().parent / "work_markers.py", once=True)
writing = load_python_file(Path(__file__).resolve().parent / "writing.py", once=True)
audit_context = load_python_file(Path(__file__).resolve().parent / "audit_context.py", once=True)
AuditContext = audit_context.AuditContext
audit_session = load_python_file(Path(__file__).resolve().parent / "audit_session.py", once=True)
engine_root_of = audit_session.engine_root_of
own_settings = audit_session.own_settings
read_session = audit_session.read_session
resolve_target = audit_session.resolve_target
unknown_module_problem = audit_session.unknown_module_problem

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "audits"
AUDITS = {
    audit.AUDIT_NAME: audit
    for audit in (
        brand_words,
        code_form,
        dead_code,
        file_name_literals,
        layout,
        machine_paths,
        markdown_fences,
        module_imports,
        name_clashes,
        named_paths,
        options_table,
        outside_places,
        personal_data,
        python_commands,
        references,
        repeated_functions,
        repeated_lines,
        tests,
        unused_options,
        validity,
        wiring_tests,
        work_markers,
        writing,
    )
}
SCRIPTED_AUDITS_OPTION = "scripted_audits"
TIMEOUT_OPTION = "test_timeout_seconds"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `audits`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Run the scripted audits of one module.")
    parser.add_argument("module", help="the folder of the module to audit")
    parser.add_argument("--audit", action="append", default=[], help="run only this audit (repeatable)")
    parser.add_argument("--out", help="write the findings to this file and print nothing")
    return parser.parse_args(list(argv))


def audits_to_run(named: List[str], turned_off: object) -> List[str]:
    """Give the audits to run in their order: the ones named, or else every audit that the option does not turn off."""
    if named:
        return [name for name in AUDITS if name in named]
    off = turned_off if isinstance(turned_off, dict) else {}
    return [name for name in AUDITS if off.get(name) is not False]


def run_audit(name: str, context: AuditContext) -> List[Finding]:
    """Run one audit, turning an exception of it into a finding so that the other audits still run."""
    try:
        return AUDITS[name].run(context)
    except Exception as error:  # an audit that breaks is a finding, never the end of the run
        return [Finding(name, "", 0, f"the audit failed: {type(error).__name__}: {error}")]


def emit(findings: List[Finding], out: Optional[str]) -> None:
    """Print the findings as lines, or write them whole to the file."""
    lines = [render_finding(finding) for finding in findings]
    if out:
        write_whole(Path(out), "".join(line + "\n" for line in lines))
    elif lines:
        print("\n".join(lines))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def find_findings(module: str, named: Sequence[str], environ: Mapping[str, str]) -> Tuple[Optional[List[Finding]], str]:
    """Run the audits named, or those the option leaves on, on a module, giving the findings, or None and why they cannot run."""
    unknown = [name for name in named if name not in AUDITS]
    if unknown:
        return None, f"unknown audit {', '.join(unknown)}; the audits are {', '.join(AUDITS)}"
    session, problem = read_session(environ)
    target = resolve_target(module)
    if target is None:
        return None, unknown_module_problem(module, problem)
    settings: Dict[str, object] = own_settings(environ)
    timeout = settings.get(TIMEOUT_OPTION)
    if not is_count(timeout, 1):
        return None, f"the option {TIMEOUT_OPTION} must be a whole number above zero"
    context = AuditContext(target, engine_root_of(session, environ), session, problem, int(timeout), tuple(host_values(socket.gethostname())))
    return [finding for name in audits_to_run(list(named), settings.get(SCRIPTED_AUDITS_OPTION)) for finding in run_audit(name, context)], ""


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Run the audits on the module and print or write the findings."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    findings, problem = find_findings(arguments.module, arguments.audit, os.environ if environ is None else environ)
    if findings is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    emit(findings, arguments.out)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
