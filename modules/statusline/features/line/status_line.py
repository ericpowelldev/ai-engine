"""The status line: a row of groups, the built-in ones from what the agent tells of the session, and each handed one from the output of its command, fitted to the terminal's width.

A group that gives nothing, and a command that fails or runs too long, are left out, so that nothing but a line of groups is ever shown. Every space inside a group is a non-breaking space, so that a terminal that wraps a line wraps it only between two groups.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Optional

from baseline.features.launching.variables import BRAND_VARIABLE, WIRED_FOLDER_VARIABLE
from lib.runs.process_tree import run_within
from lib.runs.shell import run_shell_within
from lib.runs.text_streams import STREAM_ENCODING, with_stream_encoding
from lib.sessions.folders import is_valid_session_id
from lib.sessions.values import SESSION_ID_VARIABLE

from .status_parts_file import StatusParts

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class StatusFacts:
    """What the agent tells of the session, each empty when it tells nothing: the folder the session works in, the model's name and its effort level, and the session's identifier."""

    folder: str = ""
    model: str = ""
    effort: str = ""
    session_id: str = ""


# CONSTANTS ---------------------------------------------------------------- #

BLUE = "\033[1;94m"
CYAN = "\033[1;96m"
GRAY = "\033[1;90m"
RED = "\033[1;91m"
RESET = "\033[0m"
VIOLET = "\033[1;38;5;141m"
YELLOW = "\033[1;93m"

COLOR_CODE = re.compile(r"\033\[[0-9;]*m")
NON_BREAKING_SPACE = "\u00a0"
GROUP_SEPARATOR = "   "
HOME_MARK = "~"
# The mark of a folder with changes that are not committed.
CHANGES_MARK = "\u2717"

# The longest that the command of one group, or one call of git, may run.
COMMAND_TIMEOUT_SECONDS = 5

# HELPERS ---------------------------------------------------------------- #


def visible_width(text: str) -> int:
    """Give the columns that a text takes on screen: its characters, without its color codes."""
    return len(COLOR_CODE.sub("", text))


def closed_group(text: str) -> str:
    """Give a group with each space made non-breaking and one color reset at the end, or an empty text for an empty group."""
    text = text.strip()
    if text.endswith(RESET):
        text = text[: -len(RESET)]
    return text.replace(" ", NON_BREAKING_SPACE) + RESET if text else ""


def command_environment(environ: Mapping[str, str], parts: StatusParts, session_id: str) -> Dict[str, str]:
    """Give the environment of a group's command: the one given, with the session's wired folder, brand, and identifier set when they are known."""
    environment = dict(environ)
    for name, value in ((WIRED_FOLDER_VARIABLE, parts.wired_folder), (BRAND_VARIABLE, parts.brand)):
        if value:
            environment[name] = value
    if is_valid_session_id(session_id):
        environment[SESSION_ID_VARIABLE] = session_id
    return environment


# CORE - BUILTIN GROUPS ---------------------------------------------------------------- #


def drive_letter(folder: str) -> str:
    """Give the letter of a folder's drive in lower case, or an empty text for a path without a drive."""
    return os.path.splitdrive(folder)[0].rstrip(":").lower()


def git_output(folder: str, *words: str) -> str:
    """Give what a git command prints for a folder, or an empty text when git is missing or runs too long. No optional lock is taken, so that no other git command is blocked."""
    try:
        done = run_within(["git", "--no-optional-locks", "-C", folder, *words], timeout_seconds=COMMAND_TIMEOUT_SECONDS, encoding=STREAM_ENCODING, errors="replace")
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""
    return done.stdout.strip()


def git_part(folder: str) -> str:
    """Give the git branch of a folder, with a mark when it has uncommitted changes, or an empty text outside of a repository."""
    branch = git_output(folder, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return ""
    mark = f" {YELLOW}{CHANGES_MARK}" if git_output(folder, "status", "--porcelain") else ""
    return f"{BLUE}git:({RED}{branch}{BLUE}){mark}"


def folder_group(facts: StatusFacts) -> str:
    """Give the last folder name of the session's folder, or the home mark for the home folder, then its git branch when it has one."""
    if not facts.folder:
        return ""
    is_home = os.path.realpath(facts.folder) == os.path.realpath(os.path.expanduser(HOME_MARK))
    name = HOME_MARK if is_home else os.path.basename(facts.folder.rstrip("/\\")) or drive_letter(facts.folder) or facts.folder
    branch = git_part(facts.folder)
    return f"{CYAN}{name}" + (f" {branch}" if branch else "")


def model_group(facts: StatusFacts) -> str:
    """Give the model's name, with its effort level in parentheses when there is one."""
    if not facts.model:
        return ""
    effort = f"{GRAY} ({facts.effort[:1].upper() + facts.effort[1:]})" if facts.effort else ""
    return f"{VIOLET}{facts.model}{effort}"


# The built-in groups by name, in the order they show, before the handed groups.
BUILTIN_GROUPS: Dict[str, Callable[[StatusFacts], str]] = {"folder": folder_group, "model": model_group}

# CORE - HANDED GROUPS ---------------------------------------------------------------- #


def command_group(command: str, agent_input: str, environment: Mapping[str, str], timeout: float = COMMAND_TIMEOUT_SECONDS) -> str:
    """Run a handed group's command through the shell with the agent's input on standard input, and give its output, or an empty text when it fails or runs too long."""
    try:
        done = run_shell_within(command, timeout, given=agent_input, encoding=STREAM_ENCODING, errors="replace", env=with_stream_encoding(environment))
    except (OSError, subprocess.SubprocessError, ValueError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def group_texts(facts: StatusFacts, agent_input: str, parts: StatusParts, environ: Mapping[str, str]) -> List[str]:
    """Give the text of each group of the parts file, in order, leaving out the empty ones."""
    environment = command_environment(environ, parts, facts.session_id)
    texts = []
    for group in parts.groups:
        command = group.get("command", "")
        if command:
            text = command_group(command, agent_input, environment)
        elif group["name"] in BUILTIN_GROUPS:
            text = BUILTIN_GROUPS[group["name"]](facts)
        else:
            text = ""
        texts.append(closed_group(text))
    return [text for text in texts if text]


def fit_lines(groups: List[str], width: Optional[int]) -> List[str]:
    """Put the groups on lines of at most the width in columns, moving a group that does not fit to the next line whole. An unknown width puts every group on one line."""
    lines: List[str] = []
    for group in groups:
        if lines and (width is None or visible_width(lines[-1]) + len(GROUP_SEPARATOR) + visible_width(group) <= width):
            lines[-1] += GROUP_SEPARATOR + group
        else:
            lines.append(group)
    return lines


def status_lines(facts: StatusFacts, agent_input: str, parts: StatusParts, width: Optional[int], environ: Mapping[str, str]) -> List[str]:
    """Give the lines of the status line."""
    return fit_lines(group_texts(facts, agent_input, parts, environ), width)
