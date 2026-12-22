"""options_table.py: write the table of a module's options and features with their defaults into its README, between the README's two marker lines of the generated table.

With `--check` it writes nothing, and exits 1 when the table in the README differs from the one that `module.json` gives.
Exit 2 when the module's `module.json` or README cannot be read, the options or the features are no object, or the README lacks the marker lines once each and in order.

Usage: engine.py run <module path> options-table <module folder> [--check]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.file_names import MODULE_FILE_NAME
from lib.documents.item import README_FILE
from lib.files.files import read_json_object, write_whole
from lib.options.options_table import replace_options_table

from ...audits.declared import table_options

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "options-table"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Write a module's table of options into its README.")
    parser.add_argument("folder", help="the module's folder")
    parser.add_argument("--check", action="store_true", help="write nothing, and exit 1 when the table differs")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def update_table(folder: Path, check: bool) -> bool:
    """Bring the table in the module's README up to date with its `module.json`, or only compare it with `check`, and tell whether it differed."""
    path = folder / README_FILE
    current = path.read_text(encoding="utf-8")
    wanted = replace_options_table(current, table_options(read_json_object(folder / MODULE_FILE_NAME)))
    if wanted != current and not check:
        write_whole(path, wanted)
    return wanted != current


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Write or check the table and give the exit code."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        differed = update_table(Path(arguments.folder), arguments.check)
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    if differed and arguments.check:
        say(SCRIPT_NAME, f"the table in {Path(arguments.folder) / README_FILE} is not current")
        return FAILURE_EXIT_CODE
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
