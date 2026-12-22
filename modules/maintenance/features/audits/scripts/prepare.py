"""prepare.py: prepare the judged part of an audit of a module, or of the engine outside its `modules/`: make a new run folder, write the inventory in it, and print what the readers are started with.

The run folder is a new one in this module's data folder of the session's profile. Its `inventory.json` lists the files of what is audited, tests included and fixtures left out, split into areas of at most the option `audits.area_chars` of characters that one reader each reads in full, every area with every audit item. A file that fits is never split, a larger one is split between lines, and one line over the limit is an area of its own.

It prints the run folder, the worker tier of the readers and of the second reader from the option `audits.tiers`, and one line for each area. With no folder, the engine is prepared: the one of `--root`, else the session's, else the one that runs the script. `--items` takes the items of a file in the form of `audit/items.json` in place of the ones that judge the target. An item that is not in the form is left out, with a line on standard error, but the engine's own items must all be in it.

Exit 0, and 2 with nothing written for a folder that is neither a module nor an engine, an unusable option, or a session that cannot be read.

Usage: engine.py run <module path> prepare [<folder>] [--root <engine folder>] [--items <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from lib.audits.inventory import write_inventory
from lib.audits.run_folder import INVENTORY_FILE, make_run_folder

from ..reading_inventory import add_items_argument, make_inventory
from ..runner_settings import TIER_ROLES, TIERS_OPTION, audit_options, tier_problems
from ..session import own_data_folder, own_settings, read_session
from ..target import add_target_arguments

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "prepare"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Make the run folder and the inventory of an audit.")
    add_target_arguments(parser)
    add_items_argument(parser)
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Write the inventory into a new run folder and print what the readers are started with."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    settings = own_settings(environ)
    session, session_problem = read_session(environ)
    inventory, item_problems = make_inventory(arguments.folder, arguments.root, arguments.items, environ)
    refusals = [problem for problem in (session_problem, *tier_problems(settings), *(item_problems if inventory is None else ())) if problem]
    if refusals:
        say(SCRIPT_NAME, "; ".join(refusals))
        return USAGE_EXIT_CODE
    for problem in item_problems:
        say(SCRIPT_NAME, problem)
    run_folder = make_run_folder(own_data_folder(session.places))
    write_inventory(inventory, run_folder / INVENTORY_FILE)
    print(f"run folder: {run_folder}")
    for role in TIER_ROLES:
        print(f"{role} tier: {audit_options(settings)[TIERS_OPTION][role]}")
    for area in inventory["areas"]:
        print(f"{area['id']}: {len(area['files'])} files, {area['chars']} characters")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
