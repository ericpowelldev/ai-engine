"""The limits that a profile states in its section `limits`: the names of the general ones that any code may need, and reading one group of them by its checks. A limit of 0 is no limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping

from lib.options.dotted_path import value_at
from lib.options.number_checks import is_count
from lib.options.settings_file import CheckedOptions, OptionCheck, add_issue

# CONSTANTS ---------------------------------------------------------------- #

# The group of the limits that hold for every content-type.
GENERAL_LIMITS = "general"
ALWAYS_ON_TOTAL_LIMIT = "always_on_total"
HARD_CAP_LIMIT = "hard_cap"
CHARS_PER_TOKEN_LIMIT = "chars_per_token"

# The check of a limit that code divides, counts, or cuts by, where 0 cannot mean no limit.
ONE_OR_MORE = OptionCheck(lambda value: is_count(value, 1), "a whole number of 1 or more")

# HELPERS ---------------------------------------------------------------- #


def _group_of(limits: Mapping[str, Any], group: str) -> Mapping[str, Any]:
    """Give the group at a dotted path, or an empty one when there is none."""
    found = value_at(limits, group)
    return found if isinstance(found, Mapping) else {}


# CORE - LIMITS ---------------------------------------------------------------- #


def check_limits(limits: Mapping[str, Any], defaults: Mapping[str, Any], group: str, checks: Mapping[str, OptionCheck]) -> CheckedOptions:
    """Check each limit named in the checks, in the group at a dotted path such as `workers.tiers.xs`: a stated one that fails takes the engine's own value from the defaults, with one problem, and one that nobody states is None."""
    stated, own = _group_of(limits, group), _group_of(defaults, group)
    values: Dict[str, Any] = {}
    problems: List[str] = []
    for name, check in checks.items():
        if name in stated and not check.passes(stated[name]):
            values[name] = own.get(name)
            problems.append(f"the limit {group}.{name} is not {check.wanted}, so the engine's own value applies")
        else:
            values[name] = stated.get(name)
    return CheckedOptions(values, problems)


def read_limits(context, group: str, checks: Mapping[str, OptionCheck], reports: bool = True) -> Dict[str, Any]:
    """Give the checked limits of one group of a connector's context, as `check_limits` does, adding each problem as the module's issue. A connector that shares its limits with another reports only once, by `reports`."""
    checked = check_limits(context.limits, context.limit_defaults, group, checks)
    if reports:
        for problem in checked.problems:
            add_issue(context, problem)
    return checked.values
