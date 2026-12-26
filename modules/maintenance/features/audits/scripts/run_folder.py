"""run_folder.py: make a new empty folder for the files of one audit run, and print its path.

The folder is in this module's data folder of the session's profile, so that each run keeps its inventory, ledgers, and verdicts apart. Exit 0, and 2 when the session cannot be read.

Usage: engine.py run <module path> run-folder
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import USAGE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, session_places

from ..rules.run_folder import make_run_folder
from ..session import own_data_folder


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "run-folder"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Make a new folder for the files of one audit run.")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the path of a new run folder."""
    parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        data_folder = own_data_folder(session_places(os.environ if environ is None else environ))
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(make_run_folder(data_folder).as_posix())
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
