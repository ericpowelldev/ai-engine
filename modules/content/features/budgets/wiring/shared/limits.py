"""The budgets of loads: the limits of the profile that judge loads, each held to the hard cap, and the judgment of each measured load and of each file's always-on text against its soft cap and the hard cap."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.wired_folder.writer import LOAD_PARTS, PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION, MeasuredLoad
from lib.options.caps import hard_cap_warning, soft_cap_warning
from lib.options.limits import ALWAYS_ON_TOTAL_LIMIT, GENERAL_LIMITS

# CONSTANTS ---------------------------------------------------------------- #

# The general limit that only the budgets read.
EXEMPT_SKILLS_LIMIT = "exempt_skills"
# The general limits that the hard cap holds for. In the group of a content-type, those of the parts of a load are.
GENERAL_SIZE_LIMITS = (ALWAYS_ON_TOTAL_LIMIT, PART_BODY, PART_DESCRIPTION)

# HELPERS ---------------------------------------------------------------- #


def piece_limit(limits: Mapping[str, Any], content_type: str, part: str) -> Optional[int]:
    """Give the limit of one part of a load of a content-type: the content-type's own limit, else the general one. A piece of the always-on text has only its content-type's own limit, since `always_on_total` limits each file's whole always-on text. A part with no limit, or one of 0, has none."""
    own = limits.get(content_type, {})
    if part in own:
        return own[part] or None
    return None if part == PART_ALWAYS_ON else limits[GENERAL_LIMITS].get(part) or None


def is_exempt(load: MeasuredLoad, exempt_skills: Sequence[str]) -> bool:
    """Tell whether a load is the body of an exempt skill, which no soft cap judges. Only a skill has a body."""
    return load.part == PART_BODY and load.name in exempt_skills


def _lowered_group(group: str, values: Mapping[str, Any], names: Sequence[str], hard_cap: Optional[int], problems: List[str]) -> Dict[str, Any]:
    """Give one group of limits with each named one above the hard cap lowered to it, adding a problem for each."""
    lowered = dict(values)
    for name in names:
        limit = lowered.get(name, 0)
        if hard_cap and limit > hard_cap:
            problems.append(f"the limit {group}.{name} is {limit}, over the hard cap of {hard_cap}, so the hard cap applies")
            lowered[name] = hard_cap
    return lowered


# CORE - LIMITS ---------------------------------------------------------------- #


def lower_to_hard_cap(limits: Mapping[str, Any], hard_cap: Optional[int]) -> Tuple[Dict[str, Any], List[str]]:
    """Give the limits with each size of a load above the hard cap lowered to it, and one problem for each such limit."""
    problems: List[str] = []
    lowered = {group: _lowered_group(group, values, GENERAL_SIZE_LIMITS if group == GENERAL_LIMITS else LOAD_PARTS, hard_cap, problems) for group, values in limits.items()}
    return lowered, problems


# CORE - JUDGMENT ---------------------------------------------------------------- #


def cap_warning(what: str, judged: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a judged load or total: the hard one where the hard cap applies and the size is over it, else the soft one unless the load is exempt, or None within its caps."""
    soft_limit = None if judged.get("exempt") else judged["limit"]
    hard = hard_cap_warning(what, judged["chars"], judged["hard_limit"], soft_limit, cut_percent)
    return hard or soft_cap_warning(what, judged["chars"], soft_limit, cut_percent)


def is_over_a_cap(judged: Mapping[str, Any]) -> bool:
    """Tell whether a judged load or total is over a cap."""
    return cap_warning("", judged, None) is not None


def judge_load(load: MeasuredLoad, limits: Mapping[str, Any], hard_cap: Optional[int]) -> Dict[str, Any]:
    """Give a measured load with its soft cap, the hard cap when it is a body, whether it is exempt, and whether it is over a cap, from the limits."""
    judged = {
        "path": load.path,
        "module": load.module,
        "content_type": load.content_type,
        "part": load.part,
        "chars": load.size,
        "limit": piece_limit(limits, load.content_type, load.part),
        "hard_limit": (hard_cap or None) if load.part == PART_BODY else None,
        "exempt": is_exempt(load, limits[GENERAL_LIMITS].get(EXEMPT_SKILLS_LIMIT, ())),
    }
    return {**judged, "over": is_over_a_cap(judged)}


def judge_always_on_totals(loads: Sequence[MeasuredLoad], limits: Mapping[str, Any], hard_cap: Optional[int]) -> List[Dict[str, Any]]:
    """Give, for each file that holds always-on text, its whole always-on size with the general soft cap, the hard cap, and whether it is over a cap, in the order of the loads, from the limits."""
    limit = limits[GENERAL_LIMITS].get(ALWAYS_ON_TOTAL_LIMIT) or None
    sizes: Dict[str, int] = {}
    for load in loads:
        if load.part == PART_ALWAYS_ON:
            sizes[load.path] = sizes.get(load.path, 0) + load.size
    totals = [{"path": path, "chars": chars, "limit": limit, "hard_limit": hard_cap or None} for path, chars in sizes.items()]
    return [{**total, "over": is_over_a_cap(total)} for total in totals]


def over_text(judged: Mapping[str, Any], module_text: str, cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a judged load over a cap, naming its module by the text given, or None within its caps."""
    return cap_warning(f"the {judged['part']} of {judged['content_type']} from {module_text} in {judged['path']}", judged, cut_percent)


def total_over_text(total: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a file's always-on text over a cap, or None within its caps."""
    return cap_warning(f"the always-on text in {total['path']}", total, cut_percent)
