"""The small settings file that a wiring writes for its script and the script reads: a JSON object whose keys each pass their check, and the checking of the options that it carries."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional

from lib.files.files import read_json_object, render_json_object

# TYPES ---------------------------------------------------------------- #


class OptionCheck(NamedTuple):
    """The check of one option, with the text of what a usable value is, as in "a number of seconds above zero"."""

    passes: Callable[[Any], bool]
    wanted: str


@dataclass(frozen=True)
class CheckedOptions:
    """The options of a set that pass their checks, and one problem for each option that fails."""

    values: Dict[str, Any]
    problems: List[str]


# CONSTANTS ---------------------------------------------------------------- #

# The keys that a watcher's settings file holds beside the options: the state folder, and the path of the transcript reader.
STATE_FOLDER_KEY = "state_folder"
TRANSCRIPT_READER_KEY = "transcript_reader"

# CORE - OPTION ISSUES ---------------------------------------------------------------- #


def add_issue(context, message: str) -> None:
    """Add a wiring issue of the module of a connector's context."""
    context.issues.add(context.issues.module_source(context.module_key), message)


def read_options(context, checks: Mapping[str, OptionCheck], reports: bool = True) -> Dict[str, Any]:
    """Give the checked options in effect, adding each problem as the module's issue. A connector that shares its options with another reports only once, by `reports`."""
    checked = check_options(context.options, checks, context.option_defaults)
    if reports:
        for problem in checked.problems:
            add_issue(context, problem)
    return checked.values


# CORE - OPTION SETTINGS FILE ---------------------------------------------------------------- #


def check_options(options: Mapping[str, Any], checks: Mapping[str, OptionCheck], defaults: Mapping[str, Any]) -> CheckedOptions:
    """Check each option named in the checks: give the values, where one that fails or is absent takes its default, and for each of those the problem "the option <name> is not <wanted>, so its default applies"."""
    values: Dict[str, Any] = {}
    problems: List[str] = []
    for name, check in checks.items():
        value = options.get(name)
        if check.passes(value):
            values[name] = value
        else:
            values[name] = copy.deepcopy(defaults.get(name))
            problems.append(f"the option {name} is not {check.wanted}, so its default applies")
    return CheckedOptions(values, problems)


def render_settings(values: Mapping[str, Any]) -> str:
    """Render the settings file's text from its values."""
    return render_json_object(dict(values))


def read_settings(path: Path, checks: Mapping[str, Callable[[Any], bool]]) -> Optional[Dict[str, Any]]:
    """Read a settings file as the values of the checked keys only, or None when it is missing, unreadable, or any checked key is absent or fails its check."""
    try:
        data = read_json_object(Path(path))
    except (OSError, ValueError):
        return None
    if not all(name in data and check(data[name]) for name, check in checks.items()):
        return None
    return {name: data[name] for name in checks}
