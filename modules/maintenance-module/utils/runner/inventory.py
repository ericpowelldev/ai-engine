"""inventory.py: list the files of one module and the audit items that judge it, split into areas that one reader each can read in full.

`<module>` is a folder that holds a `module.json`. The items are the module's own `audit/items.json`, then the `audit/items.json` of each loaded module that handles a content-type whose place the module has a folder for, each source once. With `--items`, the items are those of the given file, in the form of `audit/items.json`, in their place: the source of each is the name in the `module.json` beside the file's `audit/` folder, else that folder's name. The files are those that the library's inventory lists for a folder, tests included and fixtures left out. Each area holds at most the option `area_chars` of characters: a file that fits is never split, a larger one is split between lines, and one line over the limit is an area of its own. Every item is copied to every area.

It writes one JSON object (to `--out`, or to standard output) with the module's name and folder, `area_chars`, and `areas`, each with an `id`, its `chars`, its `files` (a `path`, a `first_line`, a `last_line`, and `chars` for each run of lines), and its `items` (an `id`, a `name`, a `question`, an `evidence`, and the `source` module). Exit 0, and 2 for an unknown module, an `area_chars` that is not a whole number above zero, or an `--items` file that does not hold a list.

Usage: run.sh run <entry name> inventory <module> [--out <file>] [--items <file>] [--wired <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.audits.inventory import folder_inventory, write_inventory
from lib.audits.runner_settings import count_problems
from lib.files.python_file import load_python_file

audit_runner = load_python_file(Path(__file__).resolve().parent / "audit_runner.py", once=True)
AREA_CHARS_OPTION = audit_runner.AREA_CHARS_OPTION
file_items = audit_runner.file_items
module_items = audit_runner.module_items
audit_session = load_python_file(Path(__file__).resolve().parents[1] / "audits" / "audit_session.py", once=True)
add_wired_option = audit_session.add_wired_option
own_settings = audit_session.own_settings
read_session = audit_session.read_session
resolve_target = audit_session.resolve_target
unknown_module_problem = audit_session.unknown_module_problem

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "inventory"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `inventory`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List a module's files split into areas, with the audit items that judge it.")
    parser.add_argument("module", help="the folder of the module to audit")
    parser.add_argument("--out", help="write the inventory to this file instead of printing it")
    parser.add_argument("--items", help="a file in the form of audit/items.json, whose items replace the module's")
    add_wired_option(parser)
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Build the inventory of the module and write or print it."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    session, problem = read_session(arguments.wired, environ)
    target = resolve_target(arguments.module)
    if target is None:
        say(SCRIPT_NAME, unknown_module_problem(arguments.module, problem))
        return USAGE_EXIT_CODE
    settings = own_settings(environ)
    setting_problems = count_problems(settings, [AREA_CHARS_OPTION])
    if setting_problems:
        say(SCRIPT_NAME, "; ".join(setting_problems))
        return USAGE_EXIT_CODE
    if arguments.items:
        items, items_problem = file_items(Path(arguments.items))
        if items is None:
            say(SCRIPT_NAME, items_problem)
            return USAGE_EXIT_CODE
    else:
        items = module_items(session, target)
    write_inventory(folder_inventory(target.folder, target.name, items, settings[AREA_CHARS_OPTION]), Path(arguments.out) if arguments.out else None)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
