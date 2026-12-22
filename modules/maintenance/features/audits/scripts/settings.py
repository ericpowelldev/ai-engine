"""settings.py: print this module's settings in effect, one line each with the file it comes from, and check them.

The settings are this module's as the session's profile loads it, else its defaults. Each line reads `<option> = <value>  [<file>]`. Each number must be a whole number above zero, and each worker tier the name of a tier. Exit 0, and 1 with a line on standard error for each setting that is not usable.

Usage: engine.py run <module path> settings
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import sys
from typing import Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from lib.options.setting_lines import setting_lines

from ..runner_settings import count_problems, tier_problems
from ..session import settings_and_sources


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "settings"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print this module's settings in effect.")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Print the settings in effect, and report each one that is not usable."""
    parse_arguments(sys.argv[1:] if argv is None else argv)
    settings, sources = settings_and_sources(os.environ if environ is None else environ)
    print("\n".join(setting_lines(settings, sources)))
    problems = count_problems(settings) + tier_problems(settings)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    return FAILURE_EXIT_CODE if problems else 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
