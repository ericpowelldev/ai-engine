"""limit_settings.py: the option of the limits, the limits of each worker tier from the profile, and the settings file that the wiring writes for the limit scripts and the scripts read.

It imports only the engine's library, so that both the wiring and the scripts load it.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from baseline.features.wired_folder.places import find_module_file
from lib.forms.handed import is_text
from lib.forms.worker_tiers import WORKER_TIERS
from lib.options.headroom import HEADROOM_PERCENT_TEXT, is_headroom_percent
from lib.options.limits import ONE_OR_MORE, read_limits
from lib.options.number_checks import is_count
from lib.options.settings_file import SESSIONS_FOLDER_KEY, TRANSCRIPT_READER_KEY, OptionCheck, read_settings, render_settings

# CONSTANTS ---------------------------------------------------------------- #

# The group of the module's options that holds those of the limits.
OPTION_GROUP = "limits"

GUARD_OPTION = "guard"
OPTION_CHECKS: Dict[str, OptionCheck] = {GUARD_OPTION: OptionCheck(lambda value: isinstance(value, bool), "true or false")}

# The profile's group of the limits of the workers, and its names, which the settings file keeps.
LIMIT_GROUP = "workers"
TIERS = "tiers"
SOFT_TOKENS = "soft_tokens"
TOKEN_STEP = "token_step"
TURNS = "turns"
HEADROOM_PERCENT = "headroom_percent"

# Each limit of a tier, with the least whole number it may be. Zero soft tokens or turns means none.
LIMIT_MINIMUMS = {SOFT_TOKENS: 0, TOKEN_STEP: 1, TURNS: 0}

# The limits with a range of their own, which the baseline does not check.
STEP_CHECKS: Dict[str, OptionCheck] = {TOKEN_STEP: ONE_OR_MORE}
HEADROOM_CHECKS: Dict[str, OptionCheck] = {HEADROOM_PERCENT: OptionCheck(is_headroom_percent, HEADROOM_PERCENT_TEXT)}

# The settings file, by its name in the module's folder of the wired folder.
SETTINGS_FILE_NAME = "limits.json"

# HELPERS ---------------------------------------------------------------- #


def is_tier_limits(value: Any) -> bool:
    """Tell whether a value of the settings file gives every tier each of its limits, as a whole number of at least its minimum."""
    if not isinstance(value, dict) or set(value) != set(WORKER_TIERS):
        return False
    return all(
        isinstance(limits, dict) and set(limits) == set(LIMIT_MINIMUMS) and all(is_count(limits[name], minimum) for name, minimum in LIMIT_MINIMUMS.items())
        for limits in value.values()
    )


# CORE - LIMITS ---------------------------------------------------------------- #


def _limits_of_tier(context, tier: str, reports: bool) -> Dict[str, int]:
    """Give one tier its limits from the profile, its step checked."""
    stated = context.limits[LIMIT_GROUP][TIERS][tier]
    step = read_limits(context, f"{LIMIT_GROUP}.{TIERS}.{tier}", STEP_CHECKS, reports)
    return {SOFT_TOKENS: stated[SOFT_TOKENS], **step, TURNS: stated[TURNS]}


def read_tier_limits(context, reports: bool = True) -> Dict[str, Dict[str, int]]:
    """Give each tier its limits from the profile, adding each problem as the module's issue unless `reports` is false."""
    return {tier: _limits_of_tier(context, tier, reports) for tier in WORKER_TIERS}


def read_headroom(context) -> int:
    """Give the checked headroom of the workers' limits from the profile, adding a problem as the module's issue."""
    return read_limits(context, LIMIT_GROUP, HEADROOM_CHECKS)[HEADROOM_PERCENT]


def has_turn_limit(tiers: Mapping[str, Mapping[str, int]]) -> bool:
    """Tell whether any tier has a turn limit."""
    return any(limits[TURNS] for limits in tiers.values())


# CORE - SETTINGS FILE ---------------------------------------------------------------- #


def render_limit_settings(tiers: Mapping[str, Mapping[str, int]], headroom_percent: int, sessions_folder: str, transcript_reader: str) -> str:
    """Render the settings file's text: the limits of each tier, the headroom, the sessions folder, and the path of the transcript reader."""
    return render_settings(
        {
            TIERS: dict(tiers),
            HEADROOM_PERCENT: headroom_percent,
            SESSIONS_FOLDER_KEY: sessions_folder,
            TRANSCRIPT_READER_KEY: transcript_reader,
        }
    )


def read_limit_settings(wired_folder: Path, module_key: str) -> Optional[Dict[str, Any]]:
    """Read the settings file of the module in a wired folder, or give None when it is missing or not of the form that `render_limit_settings` writes."""
    checks = {TIERS: is_tier_limits, HEADROOM_PERCENT: is_headroom_percent, SESSIONS_FOLDER_KEY: is_text, TRANSCRIPT_READER_KEY: is_text}
    path = find_module_file(wired_folder, module_key, SETTINGS_FILE_NAME)
    return read_settings(path, checks) if path is not None else None
