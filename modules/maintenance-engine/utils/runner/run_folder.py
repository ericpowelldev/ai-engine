"""run_folder.py: make a new empty folder for the files of one audit run of the engine, and print its path.

The folder is a new one inside the data folder of the script's own entry in the session's profile, `.local/modules/<module key>/`, so that each run keeps its inventory, ledgers, and verdicts apart. The session is read from the places file of the session's wired folder. Exit 0, and 2 when the session cannot be read or the script runs under no module key.

Usage: engine.py run <module path> run-folder
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_module_key, session_places
from lib.audits.run_folder import make_run_folder

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "run-folder"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `run-folder`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Make a new folder for the files of one audit run.")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the path of a new run folder."""
    parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    try:
        data_folder = Path(session_places(environ).module_data_folder) / script_module_key(environ)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(make_run_folder(data_folder))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
