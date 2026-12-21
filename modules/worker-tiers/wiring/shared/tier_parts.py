"""The parts that each tier of worker carries: the checks of the option `tier_content_types`, and the handed parts for a worker taken by content-type."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from lib.forms.handed import handed_forms
from lib.forms.worker_part import WORKER_PART, worker_part_problem
from lib.forms.worker_tiers import WORKER_TIERS, worker_tier_problem
from lib.names.names import is_valid_path_name

# CONSTANTS ---------------------------------------------------------------- #

CONTENT_TYPES_OPTION = "tier_content_types"

# CORE - TIER CONTENT TYPES ---------------------------------------------------------------- #


def tier_content_types_problem(value: Any) -> Optional[str]:
    """Return what is wrong with the option `tier_content_types`, or None: an object whose keys are tiers, each holding a list of content-type names. A tier left out carries no part."""
    if not isinstance(value, dict):
        return f"the option {CONTENT_TYPES_OPTION} is not an object"
    for tier, content_types in value.items():
        problem = worker_tier_problem(tier)
        if problem:
            return f"the option {CONTENT_TYPES_OPTION}: {problem}"
        if not isinstance(content_types, list) or not all(is_valid_path_name(name) for name in content_types):
            return f"the option {CONTENT_TYPES_OPTION}: the tier {tier} has no list of content-type names"
    return None


def content_types_by_tier(value: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """Give each tier, from the smallest to the largest, the content-types it carries from a usable option."""
    return {tier: list(value.get(tier, [])) for tier in WORKER_TIERS}


# CORE - WORKER PARTS ---------------------------------------------------------------- #


def handed_worker_parts(handoffs) -> Tuple[List[dict], List[str]]:
    """Give the parts for a worker handed in their form, in the order handed, and a problem for each value that is not."""
    return handed_forms(handoffs, WORKER_PART, worker_part_problem)


def texts_of_tier(parts: List[dict], content_types: List[str]) -> List[str]:
    """Give the text of each part whose content-type the tier carries, in the order handed."""
    return [part["text"] for part in parts if part["content_type"] in content_types]


def tier_texts(context) -> Optional[Dict[str, List[str]]]:
    """Give each tier the texts of the parts it carries, reporting each handed value out of its form, or None after reporting an option that cannot be used. The parts are read first, so that they count as read either way."""
    parts, problems = handed_worker_parts(context.handoffs)
    for part_problem in problems:
        context.issues.add(f"module {context.module}", f"{part_problem}, so it is left out")
    option = context.options.get(CONTENT_TYPES_OPTION)
    problem = tier_content_types_problem(option)
    if problem:
        context.issues.add(f"module {context.module}", f"{problem}, so no worker is written")
        return None
    return {tier: texts_of_tier(parts, content_types) for tier, content_types in content_types_by_tier(option).items()}
