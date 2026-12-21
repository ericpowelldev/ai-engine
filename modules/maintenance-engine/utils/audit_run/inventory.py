"""inventory.py: list the files of the engine and the audit items of this module that judge it, split into areas that one reader each can read in full.

The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script. The files are those that the library's inventory lists for a folder, tests included and fixtures left out. Each area holds at most `--area-chars` characters: a file that fits is never split, a larger one is split between lines, and one line over the limit is an area of its own. Every item of this module's `audit/items.json` is copied to every area.
It writes one JSON object, to `--out` or to standard output, with the engine's name and folder, `area_chars`, and `areas`, each with an `id`, its `chars`, its `files` (a `path`, a `first_line`, a `last_line`, and `chars` for each run of lines), and its `items` (an `id`, a `name`, a `question`, an `evidence`, and the `source`). Exit 2 for a root that is no folder, an `--area-chars` that is no whole number above zero, or audit items that cannot be used.

Usage: run.sh run <entry name> inventory --area-chars <number> [--root <engine folder>] [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import ENGINE_ROOT, MODULE_FILE_NAME
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from lib.audits.inventory import folder_inventory, inventory_items, write_inventory
from lib.audits.runner_settings import count_argument
from lib.files.files import read_json_object
from lib.forms.audit_items import read_audit_items

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "inventory"
MODULE_FOLDER = Path(__file__).resolve().parents[2]
INVENTORY_NAME = "engine"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List the engine's files and this module's audit items, split into areas.")
    parser.add_argument("--area-chars", type=count_argument, required=True, help="the most characters of one area")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--out", default=None, help="the file to write, by default standard output")
    return parser.parse_args(argv)


def own_items() -> List[dict]:
    """Read this module's audit items as the inventory lists them, raising ValueError when any cannot be used."""
    items, problems = read_audit_items(MODULE_FOLDER)
    if problems:
        raise ValueError("; ".join(problems))
    return inventory_items(items, read_json_object(MODULE_FOLDER / MODULE_FILE_NAME)["name"])


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Write the inventory of the engine."""
    arguments = parse_arguments(argv)
    environ = os.environ if environ is None else environ
    root = Path(arguments.root or environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT).resolve()
    if not root.is_dir():
        say(SCRIPT_NAME, f"{root} is not a folder")
        return USAGE_EXIT_CODE
    try:
        items = own_items()
    except (OSError, ValueError, KeyError) as error:
        say(SCRIPT_NAME, f"the audit items cannot be used: {error}")
        return USAGE_EXIT_CODE
    write_inventory(folder_inventory(root, INVENTORY_NAME, items, arguments.area_chars), Path(arguments.out) if arguments.out else None)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
