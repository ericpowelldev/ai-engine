"""The parts that each tier of worker carries: the usable entries of the option `tiers.tier_content_types`, and the handed parts for a worker taken by content-type."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from lib.forms.handed import handed_forms
from lib.forms.worker_part import WORKER_PART, worker_part_problem
from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem
from lib.names.names import is_valid_path_name
from lib.options.settings_file import add_issue, read_group

# CONSTANTS ---------------------------------------------------------------- #

# The group of the module's options that holds those of the tiers.
OPTION_GROUP = "tiers"
CONTENT_TYPES_OPTION = "tier_content_types"
PART_LEFT_OUT_LINE = "{problem}, so it is left out"
NOT_AN_OBJECT_LINE = "the option {option} is not an object, so no tier carries a part"
NOT_A_TIER_LINE = "the option {option}: {problem}, so it is left out"
NO_LIST_LINE = "the option {option}: the tier {tier} has no list of content-type names, so the tier gets no worker"

# CORE - TIER CONTENT TYPES ---------------------------------------------------------------- #


def usable_content_types(value: Any) -> Tuple[Dict[str, List[str]], List[str]]:
    """Give each tier whose entry of the option `tiers.tier_content_types` is usable, from the smallest to the largest, the content-types it carries, and a problem for each wrong part of the option. A tier left out of the option carries none. A key that names no tier is left out. A tier whose entry is no list of content-type names is left out of the result, and the other tiers are kept. An option that is no object gives every tier no content-type."""
    if not isinstance(value, dict):
        return {tier: [] for tier in WORKER_TIERS}, [NOT_AN_OBJECT_LINE.format(option=f"{OPTION_GROUP}.{CONTENT_TYPES_OPTION}")]
    problems = []
    for name in value:
        problem = worker_tier_problem(name)
        if problem:
            problems.append(NOT_A_TIER_LINE.format(option=f"{OPTION_GROUP}.{CONTENT_TYPES_OPTION}", problem=problem))
    usable = {}
    for tier in WORKER_TIERS:
        content_types = value.get(tier, [])
        if isinstance(content_types, list) and all(is_valid_path_name(name) for name in content_types):
            usable[tier] = list(content_types)
        else:
            problems.append(NO_LIST_LINE.format(option=f"{OPTION_GROUP}.{CONTENT_TYPES_OPTION}", tier=tier))
    return usable, problems


# CORE - WORKER PARTS ---------------------------------------------------------------- #


def handed_worker_parts(handoffs) -> Tuple[List[dict], List[str]]:
    """Give the parts for a worker handed in their form, in the order handed, and a problem for each value that is not."""
    return handed_forms(handoffs, WORKER_PART, worker_part_problem)


def texts_of_tier(parts: List[dict], content_types: List[str]) -> List[str]:
    """Give the text of each part whose content-type the tier carries, in the order handed."""
    return [part["text"] for part in parts if part["content_type"] in content_types]


def tier_texts(context) -> Dict[str, List[str]]:
    """Give each tier whose entry of the option `tiers.tier_content_types` is usable the texts of the parts it carries, reporting each handed value out of its form and each wrong part of the option."""
    parts, part_problems = handed_worker_parts(context.handoffs)
    for problem in part_problems:
        add_issue(context, PART_LEFT_OUT_LINE.format(problem=problem))
    # The guidance's read of the group reports a malformed one.
    options, _defaults = read_group(context, OPTION_GROUP, reports=False)
    content_types, option_problems = usable_content_types(options.get(CONTENT_TYPES_OPTION))
    for problem in option_problems:
        add_issue(context, problem)
    return {tier: texts_of_tier(parts, types) for tier, types in content_types.items()}
