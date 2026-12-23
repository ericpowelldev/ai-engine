"""Resolve the limits on content: the section `limits` of each profile, filled from the envs, checked against what the engine's own profile states there, and laid over the ones before it. The baseline checks the kind of each value, and the range of its own few: the code that uses any other limit checks its range."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Collection, Dict, Mapping, Optional, Sequence

from baseline.features.issues.issues import Issues
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.envs import ResolvedEnvs
from baseline.features.profiles.merge import is_empty_value, lay_over
from baseline.features.profiles.profile_file import ProfileFile
from baseline.features.wired_folder.writer import LOAD_PARTS, PART_BODY
from baseline.file_names import PROFILE_LIMITS_KEY
from lib.forms.handed import is_text
from lib.options.caps import CUT_PERCENT_KEY
from lib.options.dotted_path import value_at
from lib.options.headroom import HEADROOM_PERCENT_TEXT, is_headroom_percent
from lib.options.limits import GENERAL_LIMITS, HARD_CAP_LIMIT, check_limits
from lib.options.number_checks import is_count
from lib.options.settings_file import OptionCheck

# TYPES ---------------------------------------------------------------- #


@dataclass
class ResolvedLimits:
    """The limits in effect by group, the file that set each by its dotted path, and the engine's own limits."""

    values: Dict[str, Any] = field(default_factory=dict)
    sources: Dict[str, str] = field(default_factory=dict)
    defaults: Dict[str, Any] = field(default_factory=dict)


# CONSTANTS ---------------------------------------------------------------- #

COUNT_KIND = OptionCheck(is_count, "a whole number of 0 or more")
OBJECT_KIND = OptionCheck(lambda value: isinstance(value, dict), "an object")
TEXTS_KIND = OptionCheck(lambda value: isinstance(value, list) and all(is_text(text) for text in value), "a list of texts")

# What the name of a limit on a whole text, with what amendments added, ends in after the name of the limit on the text's own size.
AMENDED_LIMIT_ENDING = "_amended"
BODY_AMENDED_LIMIT = PART_BODY + AMENDED_LIMIT_ENDING

# The limits that the group of any content-type may state, one for each part of a load and one for a whole amended body, each beside a number that stands for its kind.
part_limit_kinds = {name: 0 for name in (*LOAD_PARTS, BODY_AMENDED_LIMIT)}

# HELPERS ---------------------------------------------------------------- #


def _kind_of(known: Any) -> OptionCheck:
    """Give the check of the kind that a known value has: an object, a list of texts, or else a whole number."""
    if isinstance(known, dict):
        return OBJECT_KIND
    return TEXTS_KIND if isinstance(known, list) else COUNT_KIND


def _zeros_for(stated: Any) -> Any:
    """Give a stated value with a 0 in place of each value that is no object."""
    return {name: _zeros_for(value) for name, value in stated.items()} if isinstance(stated, dict) else 0


def _replaced_by(stated: Any, limits: ResolvedLimits, content_types: Collection[str]) -> Dict[str, Any]:
    """Give what a profile's limits are filled over: the values beneath, and a 0 for each number that may be stated where none stands, which is each limit that any content-type's group may state and any name of an open group."""
    replaced: Dict[str, Any] = {name: dict(part_limit_kinds) for name in content_types}
    groups = stated.items() if isinstance(stated, dict) else ()
    open_groups = {name: _zeros_for(group) for name, group in groups if name in content_types and name not in limits.defaults and isinstance(group, dict)}
    lay_over(replaced, {}, open_groups, "")
    lay_over(replaced, {}, limits.values, "")
    return replaced


def _usable_values(stated: Mapping[str, Any], known: Mapping[str, Any], is_open: bool, place: str, report: Callable[[str], None]) -> Dict[str, Any]:
    """Give an object of limits without each name that the known ones lack and each value of another kind, reporting both, and without each empty value. An open one takes any other name too, for a whole number or an object of them."""
    usable: Dict[str, Any] = {}
    for name, value in stated.items():
        here = f"{place}.{name}"
        if name not in known and not is_open:
            report(f"{here} is not a limit of the engine's own profile, so it is ignored")
            continue
        known_value = known.get(name, {} if isinstance(value, dict) else 0)
        kind = _kind_of(known_value)
        if kind.passes(value):
            usable[name] = _usable_values(value, known_value, is_open, here, report) if isinstance(value, dict) else value
        elif not is_empty_value(value):
            report(f"{here} is not {kind.wanted}, so it is ignored")
    return usable


def _usable_groups(stated: Mapping[str, Any], own: Mapping[str, Any], content_types: Collection[str], report: Callable[[str], None]) -> Dict[str, Any]:
    """Give a profile's groups of limits with only their usable values, checked against the engine's own groups. A group that the engine's own profile lacks is usable when a content-type has its name."""
    usable: Dict[str, Any] = {}
    for name, group in stated.items():
        here = f"{PROFILE_LIMITS_KEY}.{name}"
        if name not in own and name not in content_types:
            report(f"{here} is neither a group of limits of the engine's own profile nor the content-type of a module that the profiles name, so it is ignored")
        elif isinstance(group, dict):
            known = {**(part_limit_kinds if name in content_types else {}), **own.get(name, {})}
            usable[name] = _usable_values(group, known, name not in own, here, report)
        elif not is_empty_value(group):
            report(f"{here} is not {OBJECT_KIND.wanted}, so it is ignored")
    return usable


def _general_checks(hard_cap: Optional[int]) -> Dict[str, OptionCheck]:
    """Give the ranges of the general limits that the baseline itself needs, from the engine's own hard cap. A profile may lower the hard cap, and never raise it or turn it off."""
    return {
        CUT_PERCENT_KEY: OptionCheck(is_headroom_percent, HEADROOM_PERCENT_TEXT),
        HARD_CAP_LIMIT: OptionCheck(lambda value: not hard_cap or 1 <= value <= hard_cap, f"a whole number from 1 to {hard_cap}, the engine's own hard cap"),
    }


def _apply_general_ranges(limits: ResolvedLimits, own_file: str, issues: Issues) -> None:
    """Give each general limit outside its range the engine's own value in place, with an issue of the file that set it."""
    own_hard_cap = limits.defaults.get(GENERAL_LIMITS, {}).get(HARD_CAP_LIMIT)
    for name, check in _general_checks(own_hard_cap).items():
        checked = check_limits(limits.values, limits.defaults, GENERAL_LIMITS, {name: check})
        for problem in checked.problems:
            path = f"{GENERAL_LIMITS}.{name}"
            issues.add(limits.sources[path], problem)
            limits.values[GENERAL_LIMITS][name] = checked.values[name]
            limits.sources[path] = own_file


# CORE - LIMITS ---------------------------------------------------------------- #


def resolve_limits(profiles: Sequence[ProfileFile], content_types: Collection[str], envs: ResolvedEnvs, issues: Issues) -> ResolvedLimits:
    """Lay the limits of each profile over those before it, the first being the engine's own, whose limits say which names and kinds the others may state. `content_types` are those that the modules which the profiles name declare."""
    limits = ResolvedLimits()
    for index, profile in enumerate(profiles):
        replaced = _replaced_by(profile.limits, limits, content_types)
        filled = EnvFiller(envs, profile.file, issues).fill(profile.limits, PROFILE_LIMITS_KEY, replaced)
        stated = {} if filled is LEFT_OUT else filled
        own = limits.defaults if index else stated
        usable = _usable_groups(stated, own, content_types, lambda message: issues.add(profile.file, message))
        lay_over(limits.values, limits.sources, usable, profile.file)
        if not index:
            limits.defaults = copy.deepcopy(limits.values)
    # An empty group is no limit, so it has no source.
    limits.sources = {path: file for path, file in limits.sources.items() if not isinstance(value_at(limits.values, path), dict)}
    _apply_general_ranges(limits, profiles[0].file, issues)
    return limits
