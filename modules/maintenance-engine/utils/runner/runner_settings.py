"""runner_settings.py: print this module's settings in effect in the session, one line each with the file it comes from, and check them.

The settings are those of the script's own entry in the session's profile, else, in no session or under no module key, this module's defaults. Each line reads `<option> = <value>  [<file>]`. Each number must be a whole number above zero and each worker tier the name of a tier: a setting that is not prints a line on standard error, and the script exits 1. Exit 0 otherwise.

Usage: engine.py run <module path> settings
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, Mapping, Optional, Sequence, Tuple

from baseline.file_names import MODULE_FILE_NAME
from baseline.launching.variables import PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, script_module_settings, script_profile
from lib.audits.runner_settings import module_defaults, settings_report

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "settings"
OWN_MODULE_FOLDER = Path(__file__).resolve().parents[2]
COUNT_OPTIONS = ("area_chars",)
TIERS_OPTION = "tiers"
TIER_ROLES = ("reader", "verifier")

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `settings`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print this module's settings in effect.")
    return parser.parse_args(list(argv))


def settings_and_sources(environ: Mapping[str, str]) -> Tuple[Dict[str, object], Dict[str, str]]:
    """Give the settings and the source of each path: of the script's own entry when the session's profile loads it, else this module's defaults."""
    try:
        loaded = script_module_settings(script_profile(environ), environ, environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None)
    except ScriptSessionError:
        return module_defaults(OWN_MODULE_FOLDER / MODULE_FILE_NAME)
    return dict(loaded.settings), dict(loaded.setting_sources)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the settings in effect, and report each one that is not usable."""
    parse_arguments(sys.argv[1:] if argv is None else argv)
    settings, sources = settings_and_sources(os.environ if environ is None else environ)
    lines, problems = settings_report(settings, sources, COUNT_OPTIONS, TIERS_OPTION, TIER_ROLES)
    print("\n".join(lines))
    for problem in problems:
        say(SCRIPT_NAME, problem)
    return FAILURE_EXIT_CODE if problems else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
