"""wire_copy.py: wire a copy of what one module is built on, and print the wiring's issues, one line each as `<source>: <message>`.

The copy is a temporary profile that extends the session's profile. A module that the profile loads is wired with the profile's own settings, and one that it does not load is turned on with every feature. The copy is wired for real, for the session's brand and without the session's project profile, in a new folder inside the system's temporary folder, which is removed before the script ends, whatever happens. The home folder is only read. Exit 0 whatever the issues, 2 for a folder that holds no module, a session that cannot be read, or no brand, and 1 when the copy cannot be wired.

Usage: engine.py run <module path> wire-copy <module folder>
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.features.launching.variables import BRAND_VARIABLE

from ..session import read_session
from ..target import resolve_target
from ..wired_copy import copy_profile, every_feature_configuration, issue_lines, profile_settings_configuration, resolve_copy, set_copy_module, wire_copy


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "wire-copy"
NO_BRAND_PROBLEM = f"no brand is known: run the script in a session, where {BRAND_VARIABLE} is set"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Wire a copy of what one module is built on, and print the wiring's issues.")
    parser.add_argument("module", help="the folder of the module")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Wire the copy and print the wiring's issues."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    session, session_problem = read_session(os.environ if environ is None else environ)
    target, problem = resolve_target(arguments.module)
    if target is not None and target.is_engine:
        problem = f"{arguments.module} is an engine, and only a module is wired"
    problem = problem or session_problem or ("" if session.brand else NO_BRAND_PROBLEM)
    if problem:
        say(SCRIPT_NAME, problem)
        return USAGE_EXIT_CODE
    try:
        engine_root = session.places.engine_root
        with copy_profile(session, Path(engine_root)) as folder:
            loaded = resolve_copy(folder, session, engine_root, None).modules
            if profile_settings_configuration(loaded, target) is not None:
                set_copy_module(folder, target.folder, every_feature_configuration(target), session, Path(engine_root))
            result = wire_copy(folder, session, engine_root, session.brand)
    except (OSError, ValueError) as error:
        say(SCRIPT_NAME, f"the copy cannot be wired for {session.brand}: {error}")
        return FAILURE_EXIT_CODE
    for line in issue_lines(result.issues):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
