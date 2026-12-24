"""The budgets of loads: the limits of the profile that judge loads, each held to the hard cap, and the judgment of each measured load, its own size and its whole size, and of each file's always-on text against its soft caps and the hard cap."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.features.profiles.limits import AMENDED_LIMIT_ENDING, BODY_AMENDED_LIMIT, part_limit_kinds
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION, MeasuredLoad
from lib.options.caps import hard_cap_warning, soft_cap_warning
from lib.options.limits import ALWAYS_ON_TOTAL_LIMIT, GENERAL_LIMITS
from lib.options.number_checks import is_count

# CONSTANTS ---------------------------------------------------------------- #

# The general limit that only the budgets read.
EXEMPT_SKILLS_LIMIT = "exempt_skills"
# The general limits that the hard cap holds for. In the group of a content-type, it holds for those of the parts of a load and of each measured kind.
GENERAL_SIZE_LIMITS = (ALWAYS_ON_TOTAL_LIMIT, PART_BODY, PART_DESCRIPTION, BODY_AMENDED_LIMIT)
CONTENT_SIZE_LIMITS = tuple(part_limit_kinds)

# HELPERS ---------------------------------------------------------------- #


def piece_limit(limits: Mapping[str, Any], content_type: str, part: str) -> Optional[int]:
    """Give the limit of one part of a load of a content-type: the content-type's own limit, else the general one. A piece of the always-on text has only its content-type's own limit, since `always_on_total` limits each file's whole always-on text. A part with no limit, or one of 0, has none."""
    own = limits.get(content_type, {})
    if part in own:
        return own[part] or None
    return None if part == PART_ALWAYS_ON else limits[GENERAL_LIMITS].get(part) or None


def has_kind_limit(limits: Mapping[str, Any], load: MeasuredLoad) -> bool:
    """Tell whether the group of a load's content-type states a limit under its kind, 0 included."""
    return bool(load.kind) and is_count(limits.get(load.content_type, {}).get(load.kind))


def amended_limit(limits: Mapping[str, Any], content_type: str, name: str, own_limit: Optional[int]) -> Optional[int]:
    """Give the limit on a whole body with what amendments added: the larger of the limit on its own text and the amended one, which comes from the content-type's own group when it states either of the two, else from the general group. With no limit on its own text, the whole has none either."""
    if not own_limit:
        return None
    group = limits.get(content_type, {})
    amended_name = name + AMENDED_LIMIT_ENDING
    source = group if name in group or amended_name in group else limits[GENERAL_LIMITS]
    amended = source.get(amended_name)
    return max(own_limit, amended) if is_count(amended) else own_limit


def own_size(judged: Mapping[str, Any]) -> int:
    """Give the size of a judged load or total without what amendments added, which only a body is judged apart from, never below 0."""
    added = judged.get("added_chars", 0) if judged.get("part") == PART_BODY else 0
    return max(0, judged["chars"] - added)


def is_exempt(load: MeasuredLoad, exempt_skills: Sequence[str]) -> bool:
    """Tell whether a load is the body of an exempt skill, which no soft cap judges. Only a skill has a body."""
    return load.part == PART_BODY and load.name in exempt_skills


def _lowered_group(group: str, values: Mapping[str, Any], names: Sequence[str], hard_cap: Optional[int], problems: List[str]) -> Dict[str, Any]:
    """Give one group of limits with each named one above the hard cap lowered to it, adding a problem for each."""
    lowered = dict(values)
    for name in names:
        limit = lowered.get(name)
        if hard_cap and is_count(limit) and limit > hard_cap:
            problems.append(f"the limit {group}.{name} is {limit}, over the hard cap of {hard_cap}, so the hard cap applies")
            lowered[name] = hard_cap
    return lowered


def _size_limit_names(content_type: str, loads: Sequence[MeasuredLoad]) -> Tuple[str, ...]:
    """Give the names of the limits of a content-type's group that can judge a load: those of the parts, and those that the kinds of its measured loads can use."""
    kinds = [load.kind for load in loads if load.content_type == content_type and load.kind]
    return tuple(dict.fromkeys((*CONTENT_SIZE_LIMITS, *kinds, *(kind + AMENDED_LIMIT_ENDING for kind in kinds))))


# CORE - LIMITS ---------------------------------------------------------------- #


def lower_to_hard_cap(limits: Mapping[str, Any], hard_cap: Optional[int], loads: Sequence[MeasuredLoad] = ()) -> Tuple[Dict[str, Any], List[str]]:
    """Give the limits with each size of a load above the hard cap lowered to it, and one problem for each such limit. The measured loads say which kinds have limits."""
    problems: List[str] = []
    lowered = {group: _lowered_group(group, values, GENERAL_SIZE_LIMITS if group == GENERAL_LIMITS else _size_limit_names(group, loads), hard_cap, problems) for group, values in limits.items()}
    return lowered, problems


# CORE - JUDGMENT ---------------------------------------------------------------- #


def cap_warning(what: str, judged: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the one warning for a judged load or total, or None within its caps: the hard one on the whole size, else unless the load is exempt, the soft one on its own text, else the soft one on the whole."""
    own_limit = None if judged.get("exempt") else judged["limit"]
    whole_limit = None if judged.get("exempt") else judged["amended_limit"]
    own = own_size(judged)
    added = judged["chars"] - own
    return (
        hard_cap_warning(what, judged["chars"], judged["hard_limit"], whole_limit, cut_percent)
        or soft_cap_warning(f"{what}, without what amendments added," if added else what, own, own_limit, cut_percent)
        or soft_cap_warning(f"{what}, with the {added} characters that amendments added,", judged["chars"], whole_limit, cut_percent)
    )


def is_over_a_cap(judged: Mapping[str, Any]) -> bool:
    """Tell whether a judged load or total is over a cap."""
    return cap_warning("", judged, None) is not None


def judge_load(load: MeasuredLoad, limits: Mapping[str, Any], hard_cap: Optional[int]) -> Dict[str, Any]:
    """Give a measured load with the soft cap on its own text and the one on the whole, which differ for a body only, the hard cap when it is a whole text, whether it is an always-on text by itself, whether it is exempt, and whether it is over a cap, from the limits."""
    by_kind = has_kind_limit(limits, load)
    name = load.kind if by_kind else load.part
    limit = piece_limit(limits, load.content_type, name)
    by_itself = by_kind and load.part == PART_ALWAYS_ON
    judged = {
        "path": load.path,
        "module": load.module,
        "content_type": load.content_type,
        "part": load.part,
        "kind": load.kind,
        "chars": load.size,
        "added_chars": load.added_chars,
        "limit": limit,
        "amended_limit": amended_limit(limits, load.content_type, name, limit) if load.part == PART_BODY else limit,
        "hard_limit": (hard_cap or None) if load.part == PART_BODY or by_itself else None,
        "by_itself": by_itself,
        "exempt": is_exempt(load, limits[GENERAL_LIMITS].get(EXEMPT_SKILLS_LIMIT, ())),
    }
    return {**judged, "over": is_over_a_cap(judged)}


def judge_always_on_totals(loads: Sequence[MeasuredLoad], limits: Mapping[str, Any], hard_cap: Optional[int]) -> List[Dict[str, Any]]:
    """Give, for each file that holds always-on text, its whole always-on size without the texts that are judged by themselves, with the general soft cap, the hard cap, and whether it is over a cap, in the order of the loads, from the limits."""
    limit = limits[GENERAL_LIMITS].get(ALWAYS_ON_TOTAL_LIMIT) or None
    sizes: Dict[str, int] = {}
    for load in loads:
        if load.part == PART_ALWAYS_ON and not has_kind_limit(limits, load):
            sizes[load.path] = sizes.get(load.path, 0) + load.size
    totals = [{"path": path, "chars": chars, "limit": limit, "amended_limit": limit, "hard_limit": hard_cap or None} for path, chars in sizes.items()]
    return [{**total, "over": is_over_a_cap(total)} for total in totals]


def over_text(judged: Mapping[str, Any], module_text: str, cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a judged load over a cap, naming its module by the text given, or None within its caps."""
    return cap_warning(f"the {judged['part']} of {judged['content_type']} from {module_text} in {judged['path']}", judged, cut_percent)


def total_over_text(total: Mapping[str, Any], cut_percent: Optional[int]) -> Optional[str]:
    """Give the warning for a file's always-on text over a cap, or None within its caps."""
    return cap_warning(f"the always-on text in {total['path']}", total, cut_percent)
