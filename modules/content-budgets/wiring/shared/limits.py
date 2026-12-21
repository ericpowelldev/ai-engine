"""The budgets of loads: the checks of the module's options, and the judgment of each measured load and of each file's always-on text against its limit less the headroom."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

from baseline.contributions.collect import PROCEDURES_TEXT_TYPE
from baseline.wired_folder.writer import LOAD_PARTS, PART_ALWAYS_ON, PART_BODY, MeasuredLoad
from lib.forms.handed import is_text
from lib.options.headroom import HEADROOM_PERCENT_TEXT, is_headroom_percent, with_headroom
from lib.options.number_checks import is_count
from lib.options.settings_file import CheckedOptions, OptionCheck, check_options

# CONSTANTS ---------------------------------------------------------------- #

LIMIT_SUFFIX = "_chars"
LOAD_LIMITS_OPTION = "load_limits"
CONTENT_TYPE_LIMITS_OPTION = "content_type_limits"
HEADROOM_PERCENT_OPTION = "headroom_percent"
EXEMPT_PROCEDURES_OPTION = "exempt_procedures"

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
    """Tell whether a value of the option `load_limits` is usable: an object of limits that holds every key."""
    return _is_usable_limits(value, complete=True)


def _is_usable_content_type_limits(value: Any) -> bool:
    """Tell whether a value of the option `content_type_limits` is usable: an object of partial objects of limits by content-type."""
    return isinstance(value, dict) and all(_is_usable_limits(limits, complete=False) for limits in value.values())


# The options, each by its check.
OPTION_CHECKS = {
    LOAD_LIMITS_OPTION: OptionCheck(_is_usable_load_limits, "an object"),
    CONTENT_TYPE_LIMITS_OPTION: OptionCheck(_is_usable_content_type_limits, "an object"),
    HEADROOM_PERCENT_OPTION: OptionCheck(is_headroom_percent, HEADROOM_PERCENT_TEXT),
    EXEMPT_PROCEDURES_OPTION: OptionCheck(lambda value: isinstance(value, list) and all(is_text(name) for name in value), "a list of texts"),
}


def piece_limit(options: Mapping[str, Any], content_type: str, part: str) -> Optional[int]:
    """Give the limit of one part of a load of a content-type: the content-type's own limit, else the general one. A piece of the always-on text has only its content-type's own limit, since the general one limits each file's whole always-on text. A part with no limit has none."""
    key = limit_key(part)
    own = options[CONTENT_TYPE_LIMITS_OPTION].get(content_type, {})
    if key in own:
        return own[key]
    return None if part == PART_ALWAYS_ON else options[LOAD_LIMITS_OPTION].get(key)


def is_exempt(load: MeasuredLoad, exempt_procedures: Sequence[str]) -> bool:
    """Tell whether a load is the body of an exempt procedure, by the name of the item it measures, which is measured and never reported."""
    return load.part == PART_BODY and load.content_type == PROCEDURES_TEXT_TYPE and load.name in exempt_procedures


def _is_over(size: int, limit: Optional[int], headroom_percent: int) -> bool:
    """Tell whether a size is over its limit less the headroom. No limit is never over."""
    return limit is not None and size > with_headroom(limit, headroom_percent)


# CORE - OPTIONS ---------------------------------------------------------------- #


def checked_options(options: Mapping[str, Any], defaults: Mapping[str, Any]) -> CheckedOptions:
    """Check the module's options: an option of the wrong form, or a missing one, takes its default, with one problem."""
    return check_options(options, OPTION_CHECKS, defaults)


# CORE - JUDGMENT ---------------------------------------------------------------- #


def judge_load(load: MeasuredLoad, options: Mapping[str, Any]) -> Dict[str, Any]:
    """Give a measured load with its limit, whether it is exempt, and whether it is over its limit less the headroom, from checked options."""
    limit = piece_limit(options, load.content_type, load.part)
    exempt = is_exempt(load, options[EXEMPT_PROCEDURES_OPTION])
    return {
        "path": load.path,
        "module": load.module,
        "content_type": load.content_type,
        "part": load.part,
        "chars": load.size,
        "limit": limit,
        "exempt": exempt,
        "over": not exempt and _is_over(load.size, limit, options[HEADROOM_PERCENT_OPTION]),
    }


def judge_always_on_totals(loads: Sequence[MeasuredLoad], options: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Give, for each file that holds always-on text, its whole always-on size with the general limit and whether it is over that limit less the headroom, in the order of the loads, from checked options. With no general limit for the always-on text there is nothing to judge, and the list is empty."""
    limit = options[LOAD_LIMITS_OPTION].get(limit_key(PART_ALWAYS_ON))
    if limit is None:
        return []
    totals: Dict[str, int] = {}
    for load in loads:
        if load.part == PART_ALWAYS_ON:
            totals[load.path] = totals.get(load.path, 0) + load.size
    return [{"path": path, "chars": chars, "limit": limit, "over": _is_over(chars, limit, options[HEADROOM_PERCENT_OPTION])} for path, chars in totals.items()]


def over_text(judged: Mapping[str, Any], headroom_percent: int, module_text: str) -> str:
    """Say in a sentence that a judged load is over its limit less the headroom, naming its module by the text given."""
    return (
        f"the {judged['part']} of {judged['content_type']} from {module_text} in {judged['path']} is {judged['chars']} characters, "
        f"over its limit of {judged['limit']} less a headroom of {headroom_percent} percent ({with_headroom(judged['limit'], headroom_percent)})"
    )


def total_over_text(total: Mapping[str, Any], headroom_percent: int) -> str:
    """Say in a sentence that a file's always-on text is over its limit less the headroom."""
    return (
        f"the always-on text in {total['path']} is {total['chars']} characters, "
        f"over its limit of {total['limit']} less a headroom of {headroom_percent} percent ({with_headroom(total['limit'], headroom_percent)})"
    )
