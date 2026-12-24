"""Hand connector of the hidden skills: hands the settings entry that keeps each skill of the option `skills.hidden` out of what Claude sees, while the architect can still type its name."""

# IMPORTS ---------------------------------------------------------------- #

from baseline.features.profiles.limits import TEXTS_KIND
from lib.options.settings_file import read_options

from ....settings.wiring.claude.settings_file import SETTINGS_HANDOFF, SETTINGS_KEY

# CONSTANTS ---------------------------------------------------------------- #

OPTION_GROUP = "skills"
HIDDEN_OPTION = "hidden"
OPTION_CHECKS = {HIDDEN_OPTION: TEXTS_KIND}

OVERRIDES_KEY = "skillOverrides"
# The state of a skill that Claude does not see and the architect can type.
HIDDEN_STATE = "user-invocable-only"

# CORE - HIDDEN SKILLS ---------------------------------------------------------------- #


def hand_hidden_skills(context) -> None:
    """Hand the settings entry of the skills that the option `skills.hidden` names, or nothing when it names none."""
    names = read_options(context, OPTION_CHECKS, group=OPTION_GROUP)[HIDDEN_OPTION]
    if names:
        context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {OVERRIDES_KEY: {name: HIDDEN_STATE for name in names}}})
