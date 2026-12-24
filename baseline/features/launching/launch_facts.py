"""The launch facts: what a module's wiring for a brand hands so that the baseline can launch that brand's agent."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Tuple

from baseline.features.launching.variables import MACHINE_VARIABLES, SESSION_VARIABLES
from lib.names.names import VARIABLE_NAME_PATTERN

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class DesktopFacts:
    """What the setting and the start of an agent's desktop app need: the variable it reads, the label of the app, its name on macOS, and its program on Windows."""

    variable: str = ""
    app_label: str = ""
    mac_app: str = ""
    windows_program: str = ""


@dataclass(frozen=True)
class LaunchFacts:
    """The program to start, the variable that names the agent's configuration folder, and the optional desktop facts."""

    program: str
    config_folder_variable: str
    desktop: Optional[DesktopFacts] = None


# CONSTANTS ---------------------------------------------------------------- #

LAUNCH_FACTS_HANDOFF = "launch_facts"

PROGRAM_KEY = "program"
CONFIG_FOLDER_VARIABLE_KEY = "config_folder_variable"
DESKTOP_KEY = "desktop"
DESKTOP_VARIABLE_KEY = "variable"
DESKTOP_APP_LABEL_KEY = "app_label"
DESKTOP_MAC_APP_KEY = "mac_app"
DESKTOP_WINDOWS_PROGRAM_KEY = "windows_program"

FACT_KEYS = (PROGRAM_KEY, CONFIG_FOLDER_VARIABLE_KEY, DESKTOP_KEY)
DESKTOP_KEYS = (DESKTOP_VARIABLE_KEY, DESKTOP_APP_LABEL_KEY, DESKTOP_MAC_APP_KEY, DESKTOP_WINDOWS_PROGRAM_KEY)

# The variables, in capitals, that launch facts may never name: the machine's own, and a session's.
REFUSED_VARIABLES = frozenset({*MACHINE_VARIABLES, *SESSION_VARIABLES})

# HELPERS ---------------------------------------------------------------- #


def _text_problem(value: Any, label: str) -> Optional[str]:
    """Name the problem of a value that must be non-empty text, or None when it is."""
    if not isinstance(value, str) or not value.strip():
        return f"{label} must be non-empty text"
    return None


def variable_problem(value: Any, label: str) -> Optional[str]:
    """Name the problem of a value that must be the name of a variable a launch may set: letters, digits, and underscores, not starting with a digit, and none of the machine's own or a session's variables."""
    problem = _text_problem(value, label)
    if problem:
        return problem
    if VARIABLE_NAME_PATTERN.match(value) is None:
        return f"{label} {value!r} must be letters, digits, and underscores, not starting with a digit"
    if value.upper() in REFUSED_VARIABLES:
        return f"{label} {value!r} is a variable that a launch never sets"
    return None


def _unknown_key_problem(value: dict, allowed: Tuple[str, ...], label: str) -> Optional[str]:
    """Name the first key of an object that the form does not have, or None when there is none."""
    unknown = sorted(str(key) for key in value if key not in allowed)
    if unknown:
        return f"{label} has {unknown[0]!r}, which the form does not have"
    return None


def _read_desktop(value: Any) -> Tuple[Optional[DesktopFacts], Optional[str]]:
    """Read the desktop facts: an object whose parts are each optional, or the problem."""
    if not isinstance(value, dict):
        return None, f"{DESKTOP_KEY} must be an object"
    problem = _unknown_key_problem(value, DESKTOP_KEYS, DESKTOP_KEY)
    if problem:
        return None, problem
    for key in DESKTOP_KEYS:
        if key in value:
            check = variable_problem if key == DESKTOP_VARIABLE_KEY else _text_problem
            problem = check(value[key], f"{DESKTOP_KEY}.{key}")
            if problem:
                return None, problem
    return DesktopFacts(**{key: value[key] for key in DESKTOP_KEYS if key in value}), None


# CORE - LAUNCH FACTS READING ---------------------------------------------------------------- #


def read_launch_facts(value: Any) -> Tuple[Optional[LaunchFacts], Optional[str]]:
    """Check a handed value against the form: the facts with no problem, or no facts with the problem as text."""
    if not isinstance(value, dict):
        return None, "the launch facts must be an object"
    problem = _unknown_key_problem(value, FACT_KEYS, "the launch facts")
    if problem:
        return None, problem
    problem = _text_problem(value.get(PROGRAM_KEY), PROGRAM_KEY) or variable_problem(value.get(CONFIG_FOLDER_VARIABLE_KEY), CONFIG_FOLDER_VARIABLE_KEY)
    if problem:
        return None, problem
    desktop = None
    if DESKTOP_KEY in value:
        desktop, problem = _read_desktop(value[DESKTOP_KEY])
        if problem:
            return None, problem
    return LaunchFacts(value[PROGRAM_KEY], value[CONFIG_FOLDER_VARIABLE_KEY], desktop), None
