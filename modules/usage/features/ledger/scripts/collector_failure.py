"""collector_failure.py: say at the start of a session that the usage collector failed, so that a report that runs short is not taken for whole.

Usage: engine.py run <module path> collector-failure
It prints one line while the failure file is in the ledger's folder that the usage settings file of the session's wired folder names, and nothing when there is no such file or no usable settings. It changes nothing.
Exit code: 0.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Mapping, Optional

from ..usage_settings import LEDGER_FOLDER_KEY, script_usage_settings, session_wired_folder
from ..usage_state import CollectorFailure, read_failure

# CORE - FAILURE ---------------------------------------------------------------- #


def recorded_failure(environ: Mapping[str, str]) -> Optional[CollectorFailure]:
    """Give the failure recorded in the ledger's folder of the session, or None when there is none or no ledger is known."""
    wired_folder = session_wired_folder(environ)
    settings = script_usage_settings(wired_folder, environ) if wired_folder is not None else None
    return read_failure(Path(settings[LEDGER_FOLDER_KEY])) if settings is not None else None


def failure_line(failure: CollectorFailure) -> str:
    """Give the line that says what the failure means for the reports, when it was, and its error."""
    moment = f"{failure.time} UTC" if failure.time else "an unknown time"
    return f"Usage reports can run short: the last run of the usage collector failed at {moment} ({failure.error or 'unknown error'})."


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the line of a recorded failure, or nothing, and return 0."""
    failure = recorded_failure(os.environ if environ is None else environ)
    if failure is not None:
        print(failure_line(failure))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
