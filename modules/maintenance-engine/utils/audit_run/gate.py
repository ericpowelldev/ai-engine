"""gate.py: refuse the report of an audit of the engine until every area was read in full, every audit item is answered with quoted evidence, and every finding has the second reader's verdict.

The inventory is the file that `inventory` wrote, and the ledger folder holds one ledger for each area, `<area id>.json`, and one `verdicts.json`, in the forms that the library's gate checks. It prints one line for each refusal as `<area id>: <what is missing>` and exits 1, or prints `passed` with the counts and exits 0. Exit 2 for an inventory or a ledger folder it cannot use.

Usage: run.sh run <entry name> gate <inventory file> <ledger folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional, Sequence

from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.audits.gate import check_gate_files, parse_gate_arguments, result_lines

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "gate"

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Check every area and print the refusals, or the pass."""
    arguments = parse_gate_arguments(SCRIPT_NAME, sys.argv[1:] if argv is None else argv)
    result, problem = check_gate_files(Path(arguments.inventory), Path(arguments.ledgers))
    if result is None:
        say(SCRIPT_NAME, problem or "the inventory cannot be used")
        return USAGE_EXIT_CODE
    print("\n".join(result_lines(result)))
    return FAILURE_EXIT_CODE if result.refusals else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
