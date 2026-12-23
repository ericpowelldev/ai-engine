"""The option of the cleanup, as a brand's wiring reads it: an option of the wrong form is a wiring issue and takes its default."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck, read_options

# CONSTANTS ---------------------------------------------------------------- #

# The group of the module's options that holds those of the cleanup.
OPTION_GROUP = "cleanup"
UNUSED_DAYS = "unused_days"

OPTION_CHECKS = {UNUSED_DAYS: OptionCheck(lambda value: is_count(value, 1), "a whole number above zero")}

# CORE - OPTIONS ---------------------------------------------------------------- #


def unused_days_option(context) -> int:
    """Give the option of the days after which an unused session folder is removed."""
    return read_options(context, OPTION_CHECKS, group=OPTION_GROUP)[UNUSED_DAYS]
