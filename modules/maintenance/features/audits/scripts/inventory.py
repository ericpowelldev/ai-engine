"""inventory.py: list the files of a module, or of the engine outside its `modules/`, and the audit items that judge it, split into areas that one reader each can read in full.

The files, the areas, the items, and the arguments are those of `prepare`, but it needs no session, makes no run folder, and reads no worker tier. Outside a session, the items of the modules that handle the target's content are not known. It writes one JSON object, to the file of `--out` or to standard output: the key of the target as `module`, its `folder`, `area_chars`, and `areas`, each with an `id`, its `chars`, its `files` (a `path`, a `first_line`, a `last_line`, and `chars` for each run of lines), and its `items` (an `id`, a `name`, a `question`, an `evidence`, and the `source`).

Exit 0, and 2 with nothing written for a folder that is neither a module nor an engine, an unusable option, or a file of items that holds no list.

Usage: engine.py run <module path> inventory [<folder>] [--root <engine folder>] [--items <file>] [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from lib.audits.inventory import write_inventory

from ..reading_inventory import add_items_argument, make_inventory
from ..target import add_target_arguments


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "inventory"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List the files and the audit items of a module or of the engine, split into areas.")
    add_target_arguments(parser)
    add_items_argument(parser)
    parser.add_argument("--out", help="write the inventory to this file instead of printing it")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Build the inventory and write or print it."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    inventory, problems = make_inventory(arguments.folder, arguments.root, arguments.items, os.environ if environ is None else environ)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    if inventory is None:
        return USAGE_EXIT_CODE
    write_inventory(inventory, Path(arguments.out) if arguments.out else None)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
