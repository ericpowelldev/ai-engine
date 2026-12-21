"""run_folder.py: make a new empty folder for the files of one audit run, and print its path.

The folder is made inside the folder given with `--base`, else inside the data folder of the script's own entry in the session's profile, so that each run keeps its inventory, ledgers, and verdicts apart. Exit 2 when no base is given and the script runs in no session or under no entry name.

Usage: run.sh run <entry name> run-folder [--base <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_entry_name, session_places
from lib.audits.run_folder import make_run_folder

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "run-folder"
RUNS_FOLDER_NAME = "audit-runs"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Make a new empty folder for one audit run.")
    parser.add_argument("--base", default=None, help="the folder to make it in, by default the data folder of the script's entry in the session's profile")
    return parser.parse_args(argv)


def base_folder(given: Optional[str], environ: Mapping[str, str]) -> Path:
    """Give the folder that holds the runs: the one given, else the runs folder in the data folder of the script's entry, raising ScriptSessionError when there is none."""
    if given:
        return Path(given)
    return Path(session_places(environ).module_data_folder) / script_entry_name(environ) / RUNS_FOLDER_NAME


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Make the run folder and print its path."""
    arguments = parse_arguments(argv)
    try:
        base = base_folder(arguments.base, os.environ if environ is None else environ)
        print(make_run_folder(base))
    except ScriptSessionError as error:
        say(SCRIPT_NAME, f"{error}, so give --base")
        return USAGE_EXIT_CODE
    except OSError as error:
        say(SCRIPT_NAME, f"the run folder cannot be made: {error}")
        return USAGE_EXIT_CODE
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
