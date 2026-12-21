"""inventory.py: list the files of the engine outside `modules/` and the audit items of this module that judge it, split into areas that one reader each can read in full.

The engine is the folder given with `--root`, else the engine's root that the session's variable names, else the engine that runs the script. The files are those that the library's inventory lists for a folder, tests included and fixtures left out, and nothing under `modules/`. Each area holds at most the option `area_chars` of characters: a file that fits is never split, a larger one is split between lines, and one line over the limit is an area of its own. Every item of this module's `audit/items.json` is copied to every area.
It writes one JSON object, to `--out` or to standard output, with the engine's name and folder, `area_chars`, and `areas`, each with an `id`, its `chars`, its `files` (a `path`, a `first_line`, a `last_line`, and `chars` for each run of lines), and its `items` (an `id`, a `name`, a `question`, an `evidence`, and the `source`). Exit 2 for a root that is no folder, an `area_chars` that is not a whole number above zero, or audit items that cannot be used.

Usage: engine.py run <module path> inventory [--root <engine folder>] [--out <file>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import List, Mapping, Optional, Sequence

from baseline.file_names import MODULES_FOLDER_NAME
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import script_engine_root
from lib.audits.inventory import folder_inventory, inventory_items, write_inventory
from lib.audits.runner_settings import count_problems
from lib.files.python_file import load_python_file
from lib.forms.audit_items import read_audit_items
from lib.names.names import path_key

runner_settings = load_python_file(Path(__file__).resolve().parent / "runner_settings.py", once=True)
settings_and_sources = runner_settings.settings_and_sources

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "inventory"
MODULE_FOLDER = Path(__file__).resolve().parents[2]
INVENTORY_NAME = "engine"
AREA_CHARS_OPTION = "area_chars"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `inventory`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="List the engine's files and this module's audit items, split into areas.")
    parser.add_argument("--root", default=None, help="the engine's folder, by default the session's engine root, else the engine that runs this script")
    parser.add_argument("--out", default=None, help="the file to write, by default standard output")
    return parser.parse_args(list(argv))


def own_items() -> List[dict]:
    """Read this module's audit items as the inventory lists them, raising ValueError when any cannot be used."""
    items, problems = read_audit_items(MODULE_FOLDER)
    if problems:
        raise ValueError("; ".join(problems))
    return inventory_items(items, path_key(MODULE_FOLDER))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Write the inventory of the engine."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    settings = settings_and_sources(environ)[0]
    setting_problems = count_problems(settings, [AREA_CHARS_OPTION])
    if setting_problems:
        say(SCRIPT_NAME, "; ".join(setting_problems))
        return USAGE_EXIT_CODE
    root = Path(script_engine_root(environ, arguments.root)).resolve()
    if not root.is_dir():
        say(SCRIPT_NAME, f"{root} is not a folder")
        return USAGE_EXIT_CODE
    try:
        items = own_items()
    except (OSError, ValueError, KeyError) as error:
        say(SCRIPT_NAME, f"the audit items cannot be used: {error}")
        return USAGE_EXIT_CODE
    inventory = folder_inventory(root, INVENTORY_NAME, items, settings[AREA_CHARS_OPTION], left_out=[root / MODULES_FOLDER_NAME])
    write_inventory(inventory, Path(arguments.out) if arguments.out else None)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
