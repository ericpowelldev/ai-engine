"""The checks of an audit runner's settings once they are given as values: the counts, such as the size of an area, and the worker tier of each role. The option names are the caller's."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

from lib.files.files import read_json_object
from lib.forms.worker_tiers import worker_tier_problem
from lib.options.number_checks import is_count
from lib.options.options_table import option_rows
from lib.options.stack_lines import setting_lines

# CORE - SETTINGS ---------------------------------------------------------------- #


def count_problems(settings: Mapping[str, Any], options: Iterable[str]) -> List[str]:
    """Give a line for each option that is no whole number above zero."""
    return [f"the option {name} is not a whole number above zero" for name in options if not is_count(settings.get(name), 1)]


def tier_problems(settings: Mapping[str, Any], option: str, roles: Iterable[str]) -> List[str]:
    """Give a line for each role whose tier, under the option's object, names no worker tier."""
    tiers = settings.get(option)
    if not isinstance(tiers, dict):
        return [f"the option {option} is not an object"]
    return [f"the option {option}.{role}: {problem}" for role in roles for problem in [worker_tier_problem(tiers.get(role))] if problem]


def default_sources(defaults: Mapping[str, Any], source: str, prefix: str = "") -> Dict[str, str]:
    """Give each dotted path of a module's defaults the source given, an object with keys standing for its paths and not for itself."""
    return {name: source for name, _ in option_rows(dict(defaults), prefix)}


def module_defaults(module_file: Path) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Read the `options` of a `module.json` as the defaults, with the file's name as the source of each, giving none when the file cannot be read or holds no object of options."""
    try:
        options = read_json_object(Path(module_file)).get("options")
    except (OSError, ValueError):
        options = None
    defaults = dict(options) if isinstance(options, dict) else {}
    return defaults, default_sources(defaults, Path(module_file).name)


def settings_report(
    settings: Mapping[str, Any],
    sources: Mapping[str, str],
    count_options: Iterable[str],
    tiers_option: str,
    tier_roles: Iterable[str],
) -> Tuple[List[str], List[str]]:
    """Give the lines that show the settings with their sources, and the problems of the counts and the worker tiers."""
    problems = count_problems(settings, count_options) + tier_problems(settings, tiers_option, tier_roles)
    return setting_lines(settings, sources), problems
