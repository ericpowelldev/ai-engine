"""The budgets of loads: the checks of the module's options, and the judgment of each measured load and of each file's always-on text against its soft cap and the hard cap."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.wired_folder.writer import LOAD_PARTS, PART_ALWAYS_ON, PART_BODY, MeasuredLoad
from lib.forms.handed import is_text
from lib.options.caps import HARD_CAP, hard_cap_warning, soft_cap_warning
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck

# CONSTANTS ---------------------------------------------------------------- #

LIMIT_SUFFIX = "_chars"
LOAD_LIMITS_OPTION = "load_limits"
CONTENT_TYPE_LIMITS_OPTION = "content_type_limits"
# The group of the module's options that holds those of the budgets.
OPTION_GROUP = "budgets"

EXEMPT_SKILLS_OPTION = "exempt_skills"

# HELPERS ---------------------------------------------------------------- #


def limit_key(part: str) -> str:
    """Name the key of a limits object that limits one part of a load."""
    return f"{part}{LIMIT_SUFFIX}"


def _is_usable_limits(value: Any, complete: bool) -> bool:
    """Tell whether a value is an object of limits: each key limits a part of a load, each value is a whole number above zero, and with `complete` every part has its key."""
    known = [limit_key(part) for part in LOAD_PARTS]
    if not isinstance(value, dict) or not set(value) <= set(known):
        return False
    return all(is_count(limit, 1) for limit in value.values()) and (not complete or set(value) == set(known))


def _is_usable_load_limits(value: Any) -> bool:
    """Tell whether a value of the option `budgets.load_limits` is usable: an object of limits that holds every key."""
    return _is_usable_limits(value, complete=True)


def _is_usable_content_type_limits(value: Any) -> bool:
    """Tell whether a value of the option `budgets.content_type_limits` is usable: an object of partial objects of limits by content-type."""
    return isinstance(value, dict) and all(_is_usable_limits(limits, complete=False) for limits in value.values())


# The options, each by its check.
OPTION_CHECKS = {
    LOAD_LIMITS_OPTION: OptionCheck(_is_usable_load_limits, "an object"),
    CONTENT_TYPE_LIMITS_OPTION: OptionCheck(_is_usable_content_type_limits, "an object"),
    EXEMPT_SKILLS_OPTION: OptionCheck(lambda value: isinstance(value, list) and all(is_text(name) for name in value), "a list of texts"),
}


def piece_limit(options: Mapping[str, Any], content_type: str, part: str) -> Optional[int]:
    """Give the limit of one part of a load of a content-type: the content-type's own limit, else the general one. A piece of the always-on text has only its content-type's own limit, since the general one limits each file's whole always-on text. A part with no limit has none."""
    key = limit_key(part)
    own = options[CONTENT_TYPE_LIMITS_OPTION].get(content_type, {})
    if key in own:
        return own[key]
    return None if part == PART_ALWAYS_ON else options[LOAD_LIMITS_OPTION].get(key)


def is_exempt(load: MeasuredLoad, exempt_skills: Sequence[str]) -> bool:
    """Tell whether a load is the body of an exempt skill, which no soft cap judges. Only a skill has a body."""
    return load.part == PART_BODY and load.name in exempt_skills


def _lowered_limits(limits: Mapping[str, int], shown: str, problems: List[str]) -> Dict[str, int]:
    """Give one object of limits with each value above the hard cap lowered to it, adding a problem for each."""
    for key, limit in limits.items():
        if limit > HARD_CAP:
            problems.append(f"the option {shown}.{key} is {limit}, over the hard cap of {HARD_CAP}, so the hard cap applies")
    return {key: min(limit, HARD_CAP) for key, limit in limits.items()}


# CORE - OPTIONS ---------------------------------------------------------------- #


def lower_to_hard_cap(options: Mapping[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Give the checked options with each limit above the hard cap lowered to it, and one problem for each such limit."""
    problems: List[str] = []
    shown = f"{OPTION_GROUP}.{CONTENT_TYPE_LIMITS_OPTION}"
    lowered = {
        **options,
        LOAD_LIMITS_OPTION: _lowered_limits(options[LOAD_LIMITS_OPTION], f"{OPTION_GROUP}.{LOAD_LIMITS_OPTION}", problems),
        CONTENT_TYPE_LIMITS_OPTION: {name: _lowered_limits(limits, f"{shown}.{name}", problems) for name, limits in options[CONTENT_TYPE_LIMITS_OPTION].items()},
    }
    return lowered, problems


# CORE - JUDGMENT ---------------------------------------------------------------- #


def cap_warning(what: str, judged: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a judged load or total: the hard one where the hard cap applies and the size is over it, else the soft one unless the load is exempt, or None within its caps."""
    soft_limit = None if judged.get("exempt") else judged["limit"]
    hard = hard_cap_warning(what, judged["chars"], soft_limit, cut_percent) if judged["hard_limit"] is not None else None
    return hard or soft_cap_warning(what, judged["chars"], soft_limit, cut_percent)


def is_over_a_cap(judged: Mapping[str, Any]) -> bool:
    """Tell whether a judged load or total is over a cap."""
    return cap_warning("", judged, None) is not None


def judge_load(load: MeasuredLoad, options: Mapping[str, Any]) -> Dict[str, Any]:
    """Give a measured load with its soft cap, the hard cap when it is a body, whether it is exempt, and whether it is over a cap, from checked options."""
    judged = {
        "path": load.path,
        "module": load.module,
        "content_type": load.content_type,
        "part": load.part,
        "chars": load.size,
        "limit": piece_limit(options, load.content_type, load.part),
        "hard_limit": HARD_CAP if load.part == PART_BODY else None,
        "exempt": is_exempt(load, options[EXEMPT_SKILLS_OPTION]),
    }
    return {**judged, "over": is_over_a_cap(judged)}


def judge_always_on_totals(loads: Sequence[MeasuredLoad], options: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Give, for each file that holds always-on text, its whole always-on size with the general soft cap, the hard cap, and whether it is over a cap, in the order of the loads, from checked options."""
    limit = options[LOAD_LIMITS_OPTION].get(limit_key(PART_ALWAYS_ON))
    sizes: Dict[str, int] = {}
    for load in loads:
        if load.part == PART_ALWAYS_ON:
            sizes[load.path] = sizes.get(load.path, 0) + load.size
    totals = [{"path": path, "chars": chars, "limit": limit, "hard_limit": HARD_CAP} for path, chars in sizes.items()]
    return [{**total, "over": is_over_a_cap(total)} for total in totals]


def over_text(judged: Mapping[str, Any], module_text: str, cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a judged load over a cap, naming its module by the text given, or None within its caps."""
    return cap_warning(f"the {judged['part']} of {judged['content_type']} from {module_text} in {judged['path']}", judged, cut_percent)


def total_over_text(total: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a file's always-on text over a cap, or None within its caps."""
    return cap_warning(f"the always-on text in {total['path']}", total, cut_percent)
