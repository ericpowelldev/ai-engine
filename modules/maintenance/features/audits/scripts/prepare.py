"""prepare.py: prepare the judged part of an audit of a module, or of the engine without its modules: make a new run folder, write its inventory and the file of each pack in it, and print what the readers are started with.

The run folder is a new one in this module's data folder of the session's profile, named for what is audited. A pack holds questions and the pieces that they ask about, up to the limit `audits.pack`, and one reader reads it. A piece that has a verdict on every question from an earlier run is left out until it or a question changes. Every pack but `everything` is handed out, unless `--pack` names the ones to hand out. `--everything` adds the full read.

It prints the run folder, the worker tier of the readers and of the second reader from the option `audits.tiers`, how many pieces have their verdicts already, and for each pack its file, the file for the ledger of its reader, both in the run folder, and its size. `--tier` takes another tier for the readers. With no folder, the engine is prepared: the one of `--root`, else the session's, else the one that runs the script. `--items` takes the items of a file in the form of `audit/items.json` in place of the ones that judge the target, and keeps their verdicts apart. An item that is not in the form is left out, with a line on standard error, but the engine's own items must all be in it.

Exit 0, and 2 with nothing written for a folder that is neither a module nor an engine, an unusable option, a pack that does not exist, or a session that cannot be read.

Usage: engine.py run <module path> prepare [<folder>] [--root <engine folder>] [--pack <name>]... [--everything] [--tier <name>] [--items <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError

from ..gate_run import ledger_file, pack_file
from ..packs import write_packs
from ..reading_inventory import add_reading_arguments, chosen_inventory, write_inventory
from ..rules.run_folder import INVENTORY_FILE, make_run_folder
from ..runner_settings import TIERS_OPTION, VERIFIER_ROLE, audit_options
from ..session import own_data_folder, own_settings, read_session

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "prepare"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Make the run folder and the packs of an audit.")
    add_reading_arguments(parser)
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Write the inventory and the packs into a new run folder and print what the readers are started with."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    inventory, problems = chosen_inventory(arguments, environ)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    session, _problem = read_session(environ)
    if inventory is None or session is None:
        return USAGE_EXIT_CODE
    try:
        data_folder = own_data_folder(session.places)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    run_folder = make_run_folder(data_folder, Path(inventory["store"]).stem)
    write_inventory(inventory, run_folder / INVENTORY_FILE)
    write_packs(inventory, run_folder)
    print(f"run folder: {run_folder.as_posix()}")
    print(f"reader tier: {inventory['tier']}")
    print(f"second reader tier: {audit_options(own_settings(environ))[TIERS_OPTION][VERIFIER_ROLE]}")
    print(f"pieces with verdicts from earlier runs: {inventory['answered_pieces']}")
    for pack in inventory["packs"]:
        print(f"read: {pack_file(run_folder, pack).name} -> {ledger_file(run_folder, pack).name} ({len(pack['pieces'])} pieces, {len(pack['items'])} questions, {pack['chars']} characters)")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
