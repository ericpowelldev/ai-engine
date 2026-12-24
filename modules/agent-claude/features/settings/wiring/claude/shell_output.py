"""Hand connector of the limit on shell output: hands the settings entry that has Claude write a longer output of a shell command to a file."""

# IMPORTS ---------------------------------------------------------------- #

from lib.options.limits import GENERAL_LIMITS, read_limits
from lib.options.settings_file import OptionCheck

from .settings_file import SETTINGS_HANDOFF, SETTINGS_KEY

# CONSTANTS ---------------------------------------------------------------- #

SHELL_OUTPUT_LIMIT = "shell_output"
SHELL_OUTPUT_KEY = "bashOutputMaxChars"
# The characters that Claude Code takes for this setting, the first and the last included. It moves any other value to the nearer end.
SHELL_OUTPUT_RANGE = (4000, 128000)
SHELL_OUTPUT_KIND = OptionCheck(lambda value: value == 0 or SHELL_OUTPUT_RANGE[0] <= value <= SHELL_OUTPUT_RANGE[1], f"0, or a whole number from {SHELL_OUTPUT_RANGE[0]} to {SHELL_OUTPUT_RANGE[1]}, which Claude Code takes")

# CORE - SHELL OUTPUT ---------------------------------------------------------------- #


def hand_shell_output(context) -> None:
    """Hand the limit `general.shell_output` as the settings entry of shell output, or nothing at 0. A value outside of the range is an issue, and the engine's own value applies."""
    limit = read_limits(context, GENERAL_LIMITS, {SHELL_OUTPUT_LIMIT: SHELL_OUTPUT_KIND})[SHELL_OUTPUT_LIMIT]
    if limit:
        context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {SHELL_OUTPUT_KEY: limit}})
