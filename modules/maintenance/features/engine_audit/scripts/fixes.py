"""fixes.py: apply the accepted fixes of an audit to the engine's files, each one proven by one test file within a time limit, and put back each one whose proof fails.

The fixes file is JSON: `{"fixes": [{"file": <path of the file, relative to the engine folder>, "old": <text to replace>, "new": <replacement text>, "proof_test": <one test file, relative to the engine folder>, "proof_seconds": <whole number of seconds>}]}`. A fix with any other field is refused.
The proof is the test file run by the Python that runs this script, as `-m unittest <file>`, from the engine folder and within the seconds given, which lie between the bounds this script sets: one test file and a time limit, never a suite.
The fixes are handled in order, each on its own. A fix is applied only when its old text occurs exactly once in its file. It is then proven, and unless the proof passes, the file is put back byte for byte, also when the script is interrupted or told to end, which Windows does without a chance to put it back. A fix with a file outside the engine folder, a missing file, an empty old text, the same old and new text, or a proof of another form is refused and changes nothing.
The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script. It prints one line for each fix as `fix <number> <file>: applied`, `refused, <reason>`, or `restored, the proof failed: <last line of its output>`, then a line with the counts. Exit 0 when every fix is applied, 1 when any is refused or restored, and 2 for a fixes file or an engine folder it cannot read.

Usage: engine.py run <module path> fixes <fixes file> [--root <engine folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import FrameType
from typing import List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import script_engine_root
from lib.files.files import temporary_folder

from ...audits.test_file_run import run_test_file

# TYPES ---------------------------------------------------------------- #


@dataclass
class Fix:
    """One fix: the text to replace in a file, the test file that proves it, and its time limit. The proof fields are checked when the fix is applied."""

    file: str
    old: str
    new: str
    proof_test: object
    proof_seconds: object
    unknown_fields: List[str] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "fixes"
TEXT_FIELDS = ("file", "old", "new")
PROOF_FIELDS = ("proof_test", "proof_seconds")
PROOF_MIN_SECONDS = 1
PROOF_MAX_SECONDS = 300
APPLIED = "applied"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Apply the accepted fixes of an audit, each proven by one test file within a time limit.")
    parser.add_argument("fixes_file", help="the JSON file that lists the fixes")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    return parser.parse_args(list(argv))


def read_fixes(path: Path) -> List[Fix]:
    """Read the fixes file, raising ValueError when it is not of its form."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read {path}: {error}")
    entries = document.get("fixes") if isinstance(document, dict) else None
    if not isinstance(entries, list):
        raise ValueError(f"{path} must hold an object with a list `fixes`")
    fixes = []
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict) or not all(isinstance(entry.get(name), str) for name in TEXT_FIELDS):
            raise ValueError(f"fix {number} must be an object whose {', '.join(TEXT_FIELDS)} are all text")
        unknown = [name for name in entry if name not in TEXT_FIELDS + PROOF_FIELDS]
        fixes.append(Fix(**{name: entry[name] for name in TEXT_FIELDS}, proof_test=entry.get("proof_test"), proof_seconds=entry.get("proof_seconds"), unknown_fields=unknown))
    return fixes


def locate_file(root: Path, relative: str) -> Optional[Path]:
    """Resolve a path relative to the engine folder, or give None when it leaves the folder or is not a file."""
    place = (root / relative).resolve()
    if root != place and root not in place.parents:
        return None
    return place if place.is_file() else None


def proof_problem(root: Path, fix: Fix) -> str:
    """Give what is wrong with the proof fields of a fix, or an empty text when they name one test file inside the folder and a time limit in range."""
    if fix.unknown_fields:
        return f"the fix has fields that are not known: {', '.join(fix.unknown_fields)}"
    seconds = fix.proof_seconds
    if not isinstance(seconds, int) or isinstance(seconds, bool) or not PROOF_MIN_SECONDS <= seconds <= PROOF_MAX_SECONDS:
        return f"proof_seconds must be a whole number from {PROOF_MIN_SECONDS} to {PROOF_MAX_SECONDS}"
    if not isinstance(fix.proof_test, str) or not fix.proof_test.endswith(".py") or locate_file(root, fix.proof_test) is None:
        return f"proof_test must name one test file inside the engine folder, and {fix.proof_test!r} is not"
    return ""


def occurrence_problem(text: str, fix: Fix) -> str:
    """Give why the old text cannot be replaced, or an empty text when it occurs exactly once."""
    if not fix.old:
        return "the old text is empty"
    if fix.old == fix.new:
        return "the old text and the new text are the same"
    count = text.count(fix.old)
    if count != 1:
        return f"the old text occurs {count} times in the file, and a fix needs exactly one"
    return ""


def exit_on_signal(number: int, _frame: Optional[FrameType]) -> None:
    """Turn a signal into an exit that unwinds the script."""
    raise SystemExit(128 + number)


def run_proof(root: Path, fix: Fix) -> str:
    """Run the proof from the engine folder in a temporary home, giving an empty text when it passes or what went wrong: the last line of its output, a timeout, or a failure to start."""
    try:
        with temporary_folder("fix-proof-home-") as home:
            return run_test_file(root, root / fix.proof_test, fix.proof_seconds, home) or ""
    except OSError as error:
        return f"the proof could not start: {error}"


# CORE - FIXES ---------------------------------------------------------------- #


def apply_fix(root: Path, fix: Fix) -> str:
    """Apply one fix and prove it, giving `applied`, `refused, <reason>`, or `restored, the proof failed: <output>`."""
    place = locate_file(root, fix.file)
    if place is None:
        return "refused, the file is not a file inside the engine folder"
    problem = proof_problem(root, fix)
    if problem:
        return f"refused, {problem}"
    original = place.read_bytes()
    try:
        text = original.decode("utf-8")
    except UnicodeDecodeError:
        return "refused, the file is not UTF-8 text"
    problem = occurrence_problem(text, fix)
    if problem:
        return f"refused, {problem}"
    passed = False
    try:
        place.write_bytes(text.replace(fix.old, fix.new).encode("utf-8"))
        failure = run_proof(root, fix)
        passed = not failure
    finally:
        if not passed:
            place.write_bytes(original)
    return APPLIED if passed else f"restored, the proof failed: {failure}"


def counts_line(outcomes: List[str]) -> str:
    """Write the line with the counts of applied, refused, and restored fixes."""
    refused = sum(1 for outcome in outcomes if outcome.startswith("refused"))
    restored = sum(1 for outcome in outcomes if outcome.startswith("restored"))
    return f"{outcomes.count(APPLIED)} applied, {refused} refused, {restored} restored"


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Apply each fix of the fixes file in order and print what happened to each."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    root = Path(script_engine_root(environ, arguments.root)).resolve()
    if not root.is_dir():
        say(SCRIPT_NAME, f"{root} is not a folder")
        return USAGE_EXIT_CODE
    try:
        fixes = read_fixes(Path(arguments.fixes_file))
    except ValueError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    signal.signal(signal.SIGTERM, exit_on_signal)
    outcomes = []
    for number, fix in enumerate(fixes, start=1):
        outcomes.append(apply_fix(root, fix))
        print(f"fix {number} {fix.file}: {outcomes[-1]}")
    print(counts_line(outcomes))
    return 0 if outcomes.count(APPLIED) == len(outcomes) else FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
