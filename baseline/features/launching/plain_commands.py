"""The shell function and the PowerShell alias that let an agent's own command, typed in a terminal, start the launcher of the default profile, so that the profile is wired first."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass

from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class PlainCommand:
    """An agent's own command, and the launcher that a terminal starts in its place."""

    program: str
    launcher: str


# CONSTANTS ---------------------------------------------------------------- #

FUNCTION_NAME_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")

# Each function starts the program itself in a session, whose profile is chosen already, and when the launcher is gone. The word `function` keeps an alias of the same name from breaking the line.
SHELL_FUNCTION = 'function %(program)s { if [ -z "${%(variable)s:-}" ] && command -v %(launcher)s >/dev/null 2>&1; then %(launcher)s "$@"; else command %(program)s "$@"; fi; }'

# An alias to a program leaves its arguments and its input as they are, which a PowerShell function does not. It is set when a terminal opens, by the same two conditions.
POWERSHELL_ALIAS = "if (-not $env:%(variable)s -and (Get-Command %(launcher)s -CommandType Application -ErrorAction SilentlyContinue)) { Set-Alias %(program)s %(launcher)s }"

# CORE - PLAIN COMMANDS ---------------------------------------------------------------- #


def can_be_function(program: str) -> bool:
    """Tell whether a program's name can name a shell function, which a path cannot."""
    return FUNCTION_NAME_PATTERN.fullmatch(program) is not None


def _filled(form: str, command: PlainCommand) -> str:
    """Fill the form of a function or an alias for a command."""
    return form % {"program": command.program, "launcher": command.launcher, "variable": WIRED_FOLDER_VARIABLE}


def shell_function(command: PlainCommand) -> str:
    """Build the function of a command for zsh and bash, on one line."""
    return _filled(SHELL_FUNCTION, command)


def powershell_alias(command: PlainCommand) -> str:
    """Build the alias of a command for PowerShell, on one line."""
    return _filled(POWERSHELL_ALIAS, command)
