"""gate.py: check the ledgers of an audit run, and say what the run still needs, or write its report.

It reads the run folder that `prepare` made. For each pack that has no ledger, or a refused one, it prints `read`, the pack's file, the file for the ledger, and why, and sets the refused ledger aside: a fresh reader reads the pack. For the breaks of the packs that passed, it writes the files that a second reader answers, and prints each as `check`. The files are named as they are in the run folder. The verdicts of a pack that passed are kept at once. When nothing is left, it writes `report.md` and prints `passed`, or `incomplete` when a pack was refused as often as it may be read, with the counts and the report's path. Then it removes the older finished runs of the same target, but as many of the latest as the option `audits.kept_runs` says, with a line on standard error for one that it cannot remove.

With `--form <pack>`, it only checks the form and the quotes of one ledger, for the reader who wrote it, and changes nothing.

Exit 0 when the gate passes or the form is right, 1 when something is left or wrong, and 2 for a run folder with no usable inventory or a pack that it lacks.

Usage: engine.py run <module path> gate <run folder> [--form <pack>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say

from ..gate_run import LEDGER_SUFFIX, NOT_READ, WAITS, GateRun, ledger_file, pack_file, read_inventory, read_ledger, run_gate, shown_problems
from ..report import counts_line, write_report
from ..rules.run_folder import remove_older_runs
from ..verdict_store import set_aside_line

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "gate"
PASSED_WORD = "passed"
INCOMPLETE_WORD = "incomplete"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Check the ledgers of an audit run.")
    parser.add_argument("run_folder", type=Path, help="the folder of the run")
    parser.add_argument("--form", metavar="PACK", help="check only the form and the quotes of the ledger of this pack")
    return parser.parse_args(list(argv))


# CORE - LINES ---------------------------------------------------------------- #


def run_lines(run_folder: Path, inventory: Mapping[str, Any], run: GateRun) -> List[str]:
    """Give the lines of what a run still needs, or of its report when it is over."""
    lines = [set_aside_line(run.set_aside)] if run.set_aside else []
    lines += [f"read: {pack_file(run_folder, reading.pack).name} -> {ledger_file(run_folder, reading.pack).name}: {shown_problems(reading.problems, inventory['shown_problems'])}" for reading in run.in_state(WAITS)]
    lines += [f"check: {file.name} -> {file.with_suffix(LEDGER_SUFFIX).name}" for file in run.second_files]
    lines += [f"not usable: {problem}" for problem in run.answer_problems]
    lines += [f"not read: {reading.pack['id']}: {shown_problems(reading.problems, inventory['shown_problems'])}" for reading in run.in_state(NOT_READ)]
    if run.is_over:
        lines.append(f"{INCOMPLETE_WORD if run.in_state(NOT_READ) else PASSED_WORD}: {counts_line(run)}")
        lines.append(f"report: {Path(write_report(run_folder, inventory, run)).as_posix()}")
    return lines


def check_form(run_folder: Path, inventory: Mapping[str, Any], name: str) -> int:
    """Print what is wrong with the form and the quotes of the ledger of one pack, and give the exit code."""
    pack = next((pack for pack in inventory["packs"] if pack["id"] == name), None)
    if pack is None:
        say(SCRIPT_NAME, f"the run has no pack {name}")
        return USAGE_EXIT_CODE
    _breaks, problems = read_ledger(ledger_file(run_folder, pack), inventory, pack)
    print("\n".join(problems or [f"the form of {name} is right"]))
    return FAILURE_EXIT_CODE if problems else 0


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Check one ledger's form, or the whole run, print what is left to do, and remove the older runs once this one is over."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    inventory, problem = read_inventory(arguments.run_folder)
    if inventory is None:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    if arguments.form:
        return check_form(arguments.run_folder, inventory, arguments.form)
    try:
        run = run_gate(arguments.run_folder, inventory)
    except TimeoutError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    print("\n".join(run_lines(arguments.run_folder, inventory, run)))
    if run.is_over:
        for problem in remove_older_runs(arguments.run_folder, inventory["kept_runs"]):
            say(SCRIPT_NAME, problem)
    return 0 if run.is_over and not run.in_state(NOT_READ) else FAILURE_EXIT_CODE


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
