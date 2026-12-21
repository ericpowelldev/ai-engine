"""settings.py: print the settings of this module in effect in the session, one line each, as `<option> = <value>  [<source>]`.

The settings are those of the script's own entry in the session's profile. Each worker tier must be the name of a tier, and each number a whole number above zero: a setting that is not prints a line on standard error, and the script exits 1. Exit 2 when the script runs in no session, or the session's profile loads no module under its entry name.

Usage: run.sh run <entry name> settings
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.launching.variables import PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, entry_settings, script_profile
from lib.audits.runner_settings import count_problems, tier_problems
from lib.options.stack_lines import setting_lines

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "settings"
COUNT_OPTIONS = ("area_chars", "test_timeout_seconds")
TIERS_OPTION = "tiers"
TIER_ROLES = ("reader", "verifier")

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the settings in effect, and report each one that is not usable."""
    environ = os.environ if environ is None else environ
    try:
        module, _resolved = entry_settings(script_profile(environ), environ.get(PROJECT_PROFILE_FOLDER_VARIABLE) or None)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print("\n".join(setting_lines(module.settings, module.setting_sources)))
    problems = count_problems(module.settings, COUNT_OPTIONS) + tier_problems(module.settings, TIERS_OPTION, TIER_ROLES)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    return FAILURE_EXIT_CODE if problems else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
