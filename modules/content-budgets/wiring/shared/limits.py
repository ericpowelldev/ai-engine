"""The budgets of loads: the checks of the module's options, and the judgment of each measured load and of each file's always-on text against its limit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence

from baseline.contributions.collect import PROCEDURES_TEXT_TYPE
from baseline.wired_folder.writer import LOAD_PARTS, PART_ALWAYS_ON, PART_BODY, MeasuredLoad
from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

LIMIT_SUFFIX = "_chars"
PERCENT = 100

# HELPERS ---------------------------------------------------------------- #


def limit_key(part: str) -> str:
    """Name the key of a limits object that limits one part of a load."""
    return f"{part}{LIMIT_SUFFIX}"


def _limits_problems(limits: Any, where: str, complete: bool) -> List[str]:
    """Report what is wrong with an object of limits: a missing key when it must be complete, an unknown key, or a value that is not a whole number above zero."""
    if not isinstance(limits, dict):
        return [f"{where} must be an object"]
    known = [limit_key(part) for part in LOAD_PARTS]
    problems = [f"{where} lacks {key}" for key in known if complete and key not in limits]
    problems += [f"{where} has {key}, which limits no part of a load" for key in limits if key not in known]
    problems += [f"{where}.{key} must be a whole number above zero" for key in known if key in limits and not is_count(limits[key], 1)]
    return problems


def _content_type_limits_problems(value: Any) -> List[str]:
    """Report what is wrong with the option `content_type_limits`: an object of partial limits objects by content-type."""
    if not isinstance(value, dict):
        return ["content_type_limits must be an object"]
    problems: List[str] = []
    for content_type, limits in value.items():
        problems += _limits_problems(limits, f"content_type_limits.{content_type}", complete=False)
    return problems


def _headroom_problems(value: Any) -> List[str]:
    """Report what is wrong with the option `headroom_percent`."""
    if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value < PERCENT:
        return []
    return [f"headroom_percent must be a number from 0 up to {PERCENT}"]


def _exempt_problems(value: Any) -> List[str]:
    """Report what is wrong with the option `exempt_procedures`."""
    if isinstance(value, list) and all(isinstance(name, str) and name for name in value):
        return []
    return ["exempt_procedures must be a list of names"]


def reporting_threshold(limit: int, headroom_percent: float) -> float:
    """Give the size above which a load is reported: its limit less the headroom."""
    return limit * (PERCENT - headroom_percent) / PERCENT


def piece_limit(options: Mapping[str, Any], content_type: str, part: str) -> Optional[int]:
    """Give the limit of one part of a load of a content-type: the content-type's own limit, else the general one. A piece of the always-on text has only its content-type's own limit, since the general one limits each file's whole always-on text."""
    key = limit_key(part)
    own = options["content_type_limits"].get(content_type, {})
    if key in own:
        return own[key]
    return None if part == PART_ALWAYS_ON else options["load_limits"][key]


def is_exempt(load: MeasuredLoad, exempt_procedures: Sequence[str]) -> bool:
    """Tell whether a load is the body of an exempt procedure, by the name of the item it measures, which is measured and never reported."""
    return load.part == PART_BODY and load.content_type == PROCEDURES_TEXT_TYPE and load.name in exempt_procedures


def _is_over(size: int, limit: Optional[int], headroom_percent: float) -> bool:
    """Tell whether a size is over its limit less the headroom. No limit is never over."""
    return limit is not None and size > reporting_threshold(limit, headroom_percent)


# CORE - OPTIONS ---------------------------------------------------------------- #


def option_problems(options: Mapping[str, Any]) -> List[str]:
    """List every problem of the options of the module, or none when they can be used."""
    problems: List[str] = []
    if "load_limits" in options:
        problems += _limits_problems(options["load_limits"], "load_limits", complete=True)
    else:
        problems.append("load_limits is missing")
    for name, check in (("content_type_limits", _content_type_limits_problems), ("headroom_percent", _headroom_problems), ("exempt_procedures", _exempt_problems)):
        problems += check(options[name]) if name in options else [f"{name} is missing"]
    return problems


# CORE - JUDGMENT ---------------------------------------------------------------- #


def judge_load(load: MeasuredLoad, options: Mapping[str, Any]) -> Dict[str, Any]:
    """Give a measured load with its limit, whether it is exempt, and whether it is over its limit less the headroom."""
    limit = piece_limit(options, load.content_type, load.part)
    exempt = is_exempt(load, options["exempt_procedures"])
    return {
        "path": load.path,
        "module": load.module,
        "content_type": load.content_type,
        "part": load.part,
        "chars": load.size,
        "limit": limit,
        "exempt": exempt,
        "over": not exempt and _is_over(load.size, limit, options["headroom_percent"]),
    }


def judge_always_on_totals(loads: Sequence[MeasuredLoad], options: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Give, for each file that holds always-on text, its whole always-on size with the general limit and whether it is over that limit less the headroom, in the order of the loads."""
    totals: Dict[str, int] = {}
    for load in loads:
        if load.part == PART_ALWAYS_ON:
            totals[load.path] = totals.get(load.path, 0) + load.size
    limit = options["load_limits"][limit_key(PART_ALWAYS_ON)]
    return [{"path": path, "chars": chars, "limit": limit, "over": _is_over(chars, limit, options["headroom_percent"])} for path, chars in totals.items()]


def over_text(judged: Mapping[str, Any], headroom_percent: float) -> str:
    """Say in a sentence that a judged load is over its limit less the headroom."""
    return (
        f"the {judged['part']} of {judged['content_type']} from module {judged['module']} in {judged['path']} is {judged['chars']} characters, "
        f"over its limit of {judged['limit']} less a headroom of {headroom_percent:g} percent ({reporting_threshold(judged['limit'], headroom_percent):g})"
    )


def total_over_text(total: Mapping[str, Any], headroom_percent: float) -> str:
    """Say in a sentence that a file's always-on text is over its limit less the headroom."""
    return (
        f"the always-on text in {total['path']} is {total['chars']} characters, "
        f"over its limit of {total['limit']} less a headroom of {headroom_percent:g} percent ({reporting_threshold(total['limit'], headroom_percent):g})"
    )
