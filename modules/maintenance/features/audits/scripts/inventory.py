"""inventory.py: show what `prepare` would hand out, as the inventory alone: the packs of evidence of a module, or of the engine without its modules, with the audit items that judge them.

The arguments are those of `prepare`, and it needs a session too, but it makes no run folder and writes no pack. It writes one JSON object, to the file of `--out` or to standard output. Its `packs` each have an `id`, the `items` with their questions, and the `pieces` with their path, lines, and text. `items_without_piece` and `unproven` list the items that nothing is handed out for and the items with no planted pair, `unchecked` the items that nobody checks with the reason of each, and `open_breaks` the breaks that earlier runs left open.

Exit 0, and 2 with nothing written for a folder that is neither a module nor an engine, an unusable option, a pack that does not exist, a session that cannot be read, or a file of items that holds no list.

Usage: engine.py run <module path> inventory [<folder>] [--root <engine folder>] [--pack <name>]... [--everything] [--tier <name>] [--items <file>] [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say

from ..reading_inventory import add_reading_arguments, chosen_inventory, write_inventory

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "inventory"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Show the packs of evidence of a module or of the engine, with their audit items.")
    add_reading_arguments(parser)
    parser.add_argument("--out", help="write the inventory to this file instead of printing it")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Build the inventory and write or print it."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    inventory, problems = chosen_inventory(arguments, os.environ if environ is None else environ)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    if inventory is None:
        return USAGE_EXIT_CODE
    write_inventory(inventory, Path(arguments.out) if arguments.out else None)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
