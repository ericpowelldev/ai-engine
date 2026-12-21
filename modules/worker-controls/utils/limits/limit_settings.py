"""limit_settings.py: the limits of each worker tier from the module's options, and the settings file that the wiring writes for the limit scripts and the scripts read.

It imports only the engine's library, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from lib.forms.handed import is_text
from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem
from lib.names.names import module_file_path
from lib.options.headroom import HEADROOM_PERCENT_TEXT, is_headroom_percent
from lib.options.number_checks import is_count
from lib.options.settings_file import STATE_FOLDER_KEY, TRANSCRIPT_READER_KEY, CheckedOptions, OptionCheck, check_options, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

GUARD_OPTION = "guard"
TIER_LIMITS_OPTION = "tier_limits"
SOFT_TOKEN_LIMIT = "soft_token_limit"
SOFT_TOKEN_STEP = "soft_token_step"
TURN_LIMIT = "turn_limit"
HEADROOM_PERCENT_OPTION = "headroom_percent"

# Each limit of a tier, with the least whole number it may be. A turn limit of zero means none.
LIMIT_MINIMUMS = {SOFT_TOKEN_LIMIT: 1, SOFT_TOKEN_STEP: 1, TURN_LIMIT: 0}

LIMIT_WANTED_ABOVE_ZERO = "a whole number above zero"
LIMIT_WANTED_FROM_ZERO = "a whole number from zero"

# The options checked one by one: the guard, the headroom, each general limit by its minimum, and the limits of the tiers.
OPTION_CHECKS: Dict[str, OptionCheck] = {
    GUARD_OPTION: OptionCheck(lambda value: isinstance(value, bool), "true or false"),
    HEADROOM_PERCENT_OPTION: OptionCheck(is_headroom_percent, HEADROOM_PERCENT_TEXT),
    **{
        name: OptionCheck(partial(is_count, minimum=minimum), LIMIT_WANTED_ABOVE_ZERO if minimum > 0 else LIMIT_WANTED_FROM_ZERO)
        for name, minimum in LIMIT_MINIMUMS.items()
    },
    TIER_LIMITS_OPTION: OptionCheck(lambda value: is_tier_limits_option(value), "an object"),
}

# The settings file, by its name in the folder of the wired folder named for the module's key.
SETTINGS_FILE_NAME = "limits.json"

# HELPERS ---------------------------------------------------------------- #


def has_usable_limits(limits: Mapping[str, Any]) -> bool:
    """Tell whether each limit present in the mapping is a whole number of at least its minimum."""
    return all(is_count(limits[name], minimum) for name, minimum in LIMIT_MINIMUMS.items() if name in limits)


def is_tier_limits_option(value: Any) -> bool:
    """Tell whether a value of the option `tier_limits` is usable: an object whose keys are tiers, each holding an object of usable limits."""
    if not isinstance(value, dict):
        return False
    return all(
        not worker_tier_problem(tier) and isinstance(limits, dict) and set(limits) <= set(LIMIT_MINIMUMS) and has_usable_limits(limits)
        for tier, limits in value.items()
    )


def is_tier_limits(value: Any) -> bool:
    """Tell whether a value of the settings file gives every tier each of its limits."""
    if not isinstance(value, dict) or set(value) != set(WORKER_TIERS):
        return False
    return all(isinstance(limits, dict) and set(limits) == set(LIMIT_MINIMUMS) and has_usable_limits(limits) for limits in value.values())


# CORE - OPTIONS ---------------------------------------------------------------- #


def checked_options(options: Mapping[str, Any], defaults: Mapping[str, Any]) -> CheckedOptions:
    """Check the options of the limits: an option of the wrong form takes its default from the module's options, with one problem."""
    return check_options(options, OPTION_CHECKS, defaults)


def limits_by_tier(options: Mapping[str, Any]) -> Dict[str, Dict[str, int]]:
    """Give each tier its limits from usable options: the general ones, with the tier's own laid over them."""
    tier_limits = options[TIER_LIMITS_OPTION]
    return {tier: {name: tier_limits.get(tier, {}).get(name, options[name]) for name in LIMIT_MINIMUMS} for tier in WORKER_TIERS}


def has_turn_limit(options: Mapping[str, Any]) -> bool:
    """Tell whether any tier has a turn limit above zero, from usable options."""
    return any(limits[TURN_LIMIT] > 0 for limits in limits_by_tier(options).values())


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def settings_path(module_key: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's key."""
    return module_file_path(module_key, SETTINGS_FILE_NAME)


def render_limit_settings(options: Mapping[str, Any], state_folder: str, transcript_reader: str) -> str:
    """Render the settings file's text: the limits of each tier, the headroom, the state folder, and the path of the transcript reader."""
    return render_settings(
        {
            TIER_LIMITS_OPTION: limits_by_tier(options),
            HEADROOM_PERCENT_OPTION: options[HEADROOM_PERCENT_OPTION],
            STATE_FOLDER_KEY: state_folder,
            TRANSCRIPT_READER_KEY: transcript_reader,
        }
    )


def read_limit_settings(wired_folder: Path, module_key: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module in a wired folder, or give None when it is missing or not of the form that `render_limit_settings` writes."""
    checks = {TIER_LIMITS_OPTION: is_tier_limits, HEADROOM_PERCENT_OPTION: is_headroom_percent, STATE_FOLDER_KEY: is_text, TRANSCRIPT_READER_KEY: is_text}
    return read_settings(Path(wired_folder) / settings_path(module_key), checks)
