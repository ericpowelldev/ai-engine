"""The options and the limits that the scripts of this module read, each under the group `audits`, the options in its `module.json` and the limits in a profile, and the checks of their values."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Iterable, List, Mapping, NamedTuple, Tuple

from lib.forms.worker_tiers import worker_tier_problem
from lib.options.limits import ONE_OR_MORE, check_limits
from lib.options.number_checks import is_count

# TYPES ---------------------------------------------------------------- #


class AuditLimits(NamedTuple):
    """The sizes of the audits, each named as its limit: in characters, but for the numbers of what is shown for an option and of the problems shown of a pack."""

    mark: int
    option_document_lines: int
    option_readers: int
    option_tests: int
    pack: int
    shown_piece: int
    shown_problems: int
    whole_function: int


# CONSTANTS ---------------------------------------------------------------- #

AUDITS_GROUP = "audits"
KEPT_RUNS_OPTION = "kept_runs"
SCRIPTED_AUDITS_OPTION = "scripted_audits"
TIERS_OPTION = "tiers"
TIMEOUT_OPTION = "test_timeout_seconds"

COUNT_OPTIONS = (KEPT_RUNS_OPTION, TIMEOUT_OPTION)
READER_ROLE = "reader"
VERIFIER_ROLE = "verifier"
TIER_ROLES = (READER_ROLE, VERIFIER_ROLE)

# HELPERS ---------------------------------------------------------------- #


def audit_options(settings: Mapping[str, Any]) -> Mapping[str, Any]:
    """Give the options of the group `audits` in the module's settings, or none when the group is no object."""
    group = settings.get(AUDITS_GROUP)
    return group if isinstance(group, dict) else {}


def option_label(name: str) -> str:
    """Name an option of the group as an issue does, by its dotted name."""
    return f"the option {AUDITS_GROUP}.{name}"


# CORE - CHECKS ---------------------------------------------------------------- #


def audit_limits(limits: Mapping[str, Any], defaults: Mapping[str, Any]) -> Tuple[AuditLimits, List[str]]:
    """Give the limits of the group `audits` with a line for each one that is not usable, so the engine's own value applies."""
    checked = check_limits(limits, defaults, AUDITS_GROUP, {name: ONE_OR_MORE for name in AuditLimits._fields})
    return AuditLimits(**checked.values), checked.problems


def count_problems(settings: Mapping[str, Any], options: Iterable[str] = COUNT_OPTIONS) -> List[str]:
    """Give a line for each option that is no whole number above zero."""
    values = audit_options(settings)
    return [f"{option_label(name)} is not a whole number above zero" for name in options if not is_count(values.get(name), 1)]


def tier_problems(settings: Mapping[str, Any]) -> List[str]:
    """Give a line for each role whose tier names no worker tier."""
    tiers = audit_options(settings).get(TIERS_OPTION)
    if not isinstance(tiers, dict):
        return [f"{option_label(TIERS_OPTION)} is not an object"]
    return [f"{option_label(TIERS_OPTION)}.{role}: {problem}" for role in TIER_ROLES for problem in [worker_tier_problem(tiers.get(role))] if problem]
