"""limit_settings.py: the limits of each worker tier from the module's options, and the settings file that the wiring writes for the limit scripts and the scripts read.

It imports only the engine's library, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem
from lib.options.number_checks import is_count, is_filled_text
from lib.options.settings_file import OptionCheck, check_options, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

GUARD_OPTION = "guard"
TIER_LIMITS_OPTION = "tier_limits"
SOFT_TOKEN_LIMIT = "soft_token_limit"
SOFT_TOKEN_STEP = "soft_token_step"
TURN_LIMIT = "turn_limit"

# Each limit of a tier, with the least whole number it may be. A turn limit of zero means none.
LIMIT_MINIMUMS = {SOFT_TOKEN_LIMIT: 1, SOFT_TOKEN_STEP: 1, TURN_LIMIT: 0}

# The options checked one by one: the guard, and each general limit by its minimum.
OPTION_CHECKS: Dict[str, OptionCheck] = {
    GUARD_OPTION: OptionCheck(lambda value: isinstance(value, bool), "true or false"),
    **{name: OptionCheck(partial(is_count, minimum=minimum), f"a whole number of at least {minimum}") for name, minimum in LIMIT_MINIMUMS.items()},
}

# The settings file, by its name in the folder of the wired folder named for the module's entry, and its keys.
SETTINGS_FILE_NAME = "limits.json"
STATE_FOLDER_KEY = "state_folder"
TRANSCRIPT_READER_KEY = "transcript_reader"

# HELPERS ---------------------------------------------------------------- #


def limit_problems(values: Mapping[str, Any], label: str) -> List[str]:
    """Give a problem for each limit present in the values that is no whole number of at least its minimum."""
    return [
        f"{label}{name} is not a whole number of at least {minimum}"
        for name, minimum in LIMIT_MINIMUMS.items()
        if name in values and not is_count(values[name], minimum)
    ]


def tier_limits_problems(tier_limits: Any) -> List[str]:
    """Give a problem for each part of the option `tier_limits` that cannot be used: it is an object whose keys are tiers, each holding an object of limits."""
    if not isinstance(tier_limits, dict):
        return [f"the option {TIER_LIMITS_OPTION} is not an object"]
    problems: List[str] = []
    for tier, limits in tier_limits.items():
        tier_problem = worker_tier_problem(tier)
        if tier_problem:
            problems.append(f"the option {TIER_LIMITS_OPTION}: {tier_problem}")
        elif not isinstance(limits, dict) or not set(limits) <= set(LIMIT_MINIMUMS):
            problems.append(f"the option {TIER_LIMITS_OPTION}.{tier} is not an object of {', '.join(LIMIT_MINIMUMS)}")
        else:
            problems += limit_problems(limits, f"the option {TIER_LIMITS_OPTION}.{tier}.")
    return problems


def is_tier_limits(value: Any) -> bool:
    """Tell whether a value of the settings file gives every tier each of its limits."""
    if not isinstance(value, dict) or set(value) != set(WORKER_TIERS):
        return False
    return all(isinstance(limits, dict) and set(limits) == set(LIMIT_MINIMUMS) and not limit_problems(limits, "") for limits in value.values())


# CORE - OPTIONS ---------------------------------------------------------------- #


def options_problems(options: Mapping[str, Any]) -> List[str]:
    """Give a problem for each option that cannot be used: the guard and each general limit by their checks, and `tier_limits` of its form."""
    return check_options(options, OPTION_CHECKS).problems + tier_limits_problems(options.get(TIER_LIMITS_OPTION))


def limits_by_tier(options: Mapping[str, Any]) -> Dict[str, Dict[str, int]]:
    """Give each tier its limits from usable options: the general ones, with the tier's own laid over them."""
    tier_limits = options[TIER_LIMITS_OPTION]
    return {tier: {name: tier_limits.get(tier, {}).get(name, options[name]) for name in LIMIT_MINIMUMS} for tier in WORKER_TIERS}


def has_turn_limit(options: Mapping[str, Any]) -> bool:
    """Tell whether any tier has a turn limit above zero, from usable options."""
    return any(limits[TURN_LIMIT] > 0 for limits in limits_by_tier(options).values())


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def settings_path(entry_name: str) -> str:
    """Give the path of the settings file in the wired folder, under the folder named for the module's entry."""
    return f"{entry_name}/{SETTINGS_FILE_NAME}"


def render_limit_settings(options: Mapping[str, Any], state_folder: str, transcript_reader: str) -> str:
    """Render the settings file's text: the limits of each tier, the state folder, and the path of the transcript reader."""
    return render_settings({TIER_LIMITS_OPTION: limits_by_tier(options), STATE_FOLDER_KEY: state_folder, TRANSCRIPT_READER_KEY: transcript_reader})


def read_limit_settings(wired_folder: Path, entry_name: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module's entry in a wired folder, or give None when it is missing or not of the form that `render_limit_settings` writes."""
    checks = {TIER_LIMITS_OPTION: is_tier_limits, STATE_FOLDER_KEY: is_filled_text, TRANSCRIPT_READER_KEY: is_filled_text}
    return read_settings(Path(wired_folder) / settings_path(entry_name), checks)
