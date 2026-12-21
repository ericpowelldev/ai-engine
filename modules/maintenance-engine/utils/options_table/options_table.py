"""options_table.py: write the table of a module's options with their defaults into its README, between the README's two marker lines of the generated table.

With `--check` it writes nothing, and exits 1 when the table in the README differs from the one that the module's `options` give. Exit 2 when the module's `module.json` or README cannot be read, the options are no object, or the README lacks the marker lines once each and in order.

Usage: engine.py run <module path> options-table <module folder> [--check]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from baseline.file_names import MODULE_FILE_NAME
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from lib.files.files import read_json_object, write_whole
from lib.options.options_table import OptionsTableError, replace_options_table

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "options-table"
README_NAME = "README.md"
OPTIONS_KEY = "options"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Write a module's table of options into its README.")
    parser.add_argument("folder", help="the module's folder")
    parser.add_argument("--check", action="store_true", help="write nothing, and exit 1 when the table differs")
    return parser.parse_args(list(argv))


def read_options(folder: Path) -> dict:
    """Read the options of a module's `module.json`, raising ValueError when they cannot be read or are no object."""
    path = folder / MODULE_FILE_NAME
    try:
        options = read_json_object(path).get(OPTIONS_KEY, {})
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read {path}: {error}")
    if not isinstance(options, dict):
        raise ValueError(f"the {OPTIONS_KEY} of {path} are no object")
    return options


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def update_table(folder: Path, check: bool) -> bool:
    """Bring the README's table up to date, or only compare it with `check`, and tell whether it differed."""
    path = folder / README_NAME
    try:
        current = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read {path}: {error}")
    wanted = replace_options_table(current, read_options(folder))
    if wanted == current:
        return False
    if not check:
        write_whole(path, wanted)
    return True


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Write or check the table and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    folder = Path(arguments.folder)
    try:
        differed = update_table(folder, arguments.check)
    except (OptionsTableError, ValueError) as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    if differed and arguments.check:
        say(SCRIPT_NAME, f"the table in {folder / README_NAME} is not current")
        return FAILURE_EXIT_CODE
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
