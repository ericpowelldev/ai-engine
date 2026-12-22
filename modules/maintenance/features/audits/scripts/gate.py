"""gate.py: check the readers' ledgers of an audit run against its inventory, and print `passed` with the counts, or one line for each refusal.

The run folder holds `inventory.json`, as `prepare` wrote it, one ledger for each area, `<area id>.json`, and `verdicts.json`. `--inventory` names an inventory file in its place, and `--ledgers` a folder of the ledgers and the verdicts, and with both, no run folder is needed. Exit 0 when the gate passes, 1 with the refusals, and 2 for a run folder with no usable inventory, a missing ledger folder, or files that are not named.

Usage: engine.py run <module path> gate [<run folder>] [--inventory <file>] [--ledgers <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.audits.gate import check_gate_files, result_lines
from lib.audits.run_folder import INVENTORY_FILE

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "gate"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Check the ledgers of an audit run against its inventory.")
    parser.add_argument("run_folder", nargs="?", type=Path, help="the folder of the run")
    parser.add_argument("--inventory", type=Path, help="the inventory file, by default the one of the run folder")
    parser.add_argument("--ledgers", type=Path, help="the folder of the ledgers and the verdicts, by default the run folder")
    arguments = parser.parse_args(list(argv))
    if arguments.run_folder is None and (arguments.inventory is None or arguments.ledgers is None):
        parser.error("give the run folder, or both --inventory and --ledgers")
    return arguments


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Check every area and print the refusals, or the pass."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    result, problem = check_gate_files(arguments.inventory or arguments.run_folder / INVENTORY_FILE, arguments.ledgers or arguments.run_folder)
    if result is None:
        say(SCRIPT_NAME, problem or "the inventory cannot be used")
        return USAGE_EXIT_CODE
    print("\n".join(result_lines(result)))
    return FAILURE_EXIT_CODE if result.refusals else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
