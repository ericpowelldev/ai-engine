"""The options that the scripts of this module read, and the checks of their values."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Iterable, List, Mapping

from lib.forms.worker_tiers import worker_tier_problem
from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

AREA_CHARS_OPTION = "area_chars"
SCRIPTED_AUDITS_OPTION = "scripted_audits"
TIERS_OPTION = "tiers"
TIMEOUT_OPTION = "test_timeout_seconds"

COUNT_OPTIONS = (AREA_CHARS_OPTION, TIMEOUT_OPTION)
TIER_ROLES = ("reader", "verifier")

# CORE - CHECKS ---------------------------------------------------------------- #


def count_problems(settings: Mapping[str, Any], options: Iterable[str] = COUNT_OPTIONS) -> List[str]:
    """Give a line for each option that is no whole number above zero."""
    return [f"the option {name} is not a whole number above zero" for name in options if not is_count(settings.get(name), 1)]


def tier_problems(settings: Mapping[str, Any]) -> List[str]:
    """Give a line for each role whose tier names no worker tier."""
    tiers = settings.get(TIERS_OPTION)
    if not isinstance(tiers, dict):
        return [f"the option {TIERS_OPTION} is not an object"]
    return [f"the option {TIERS_OPTION}.{role}: {problem}" for role in TIER_ROLES for problem in [worker_tier_problem(tiers.get(role))] if problem]
