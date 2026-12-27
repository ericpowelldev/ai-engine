"""The branches and worktrees that the text of a shell command makes. Only a git command that makes one counts, not one that lists, switches to, or removes one.

The text is in the form of `name_form`, in which the case of a flag can be lost, so a flag counts in either case. What cannot be read for certain makes nothing.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Callable, Dict, List, Sequence, Set, Tuple

from .leftovers import COMMAND_SEPARATOR

# TYPES ---------------------------------------------------------------- #


@dataclass
class MadeNames:
    """The names that some commands make: of branches, and of worktrees, each by the name of its folder and by the branch that is made with it."""

    branches: Set[str] = field(default_factory=set)
    worktrees: Set[str] = field(default_factory=set)


# CONSTANTS ---------------------------------------------------------------- #

# What can stand before the program of a command: an opening of a group, a word of the shell, or a variable that is set for it.
LEADING_WORD = re.compile(r"[({!]+|if|then|else|do|time|\w+=.*")
GIT_PROGRAMS = ("git", "git.exe")
# The options before git's own subcommand that take the next word as their value.
GIT_VALUE_OPTIONS = ("-c", "-C", "--git-dir", "--work-tree", "--namespace")

# The options that make a branch, by the subcommand.
SWITCH_MAKERS = {"checkout": ("-b", "-B"), "switch": ("-c", "-C", "--create", "--force-create")}
# The options with which the subcommand `branch` still makes a branch. Any other one lists, renames, or removes.
BRANCH_OPTIONS = ("-f", "--force", "-q", "--quiet", "-t", "--track", "--no-track", "--create-reflog")
WORKTREE_MAKERS = ("-b", "-B")
WORKTREE_VALUE_OPTIONS = (*WORKTREE_MAKERS, "--reason")
DETACHING_OPTIONS = ("-d", "--detach")

# HELPERS ---------------------------------------------------------------- #


def words_of(part: str) -> List[str]:
    """Split one command into its words, without their quotes where these are whole."""
    try:
        return shlex.split(part)
    except ValueError:
        return part.split()


def git_arguments(part: str) -> List[str]:
    """Give the subcommand of a git command and what follows it, or nothing for any other command."""
    words = words_of(part)
    while words and LEADING_WORD.fullmatch(words[0]):
        words.pop(0)
    if not words or PurePosixPath(words[0].lstrip("(")).name not in GIT_PROGRAMS:
        return []
    del words[0]
    while words and words[0].startswith("-"):
        del words[: 2 if words[0] in GIT_VALUE_OPTIONS else 1]
    return words


def values_after(words: Sequence[str], options: Sequence[str]) -> List[str]:
    """Give the word after each of some options."""
    return [value for option, value in zip(words, words[1:]) if option in options]


# CORE - MADE NAMES ---------------------------------------------------------------- #


def add_switched(made: MadeNames, subcommand: str, words: Sequence[str]) -> None:
    """Add the branch that a switch makes, and none for a plain one."""
    made.branches.update(values_after(words, SWITCH_MAKERS[subcommand]))


def add_branch(made: MadeNames, _subcommand: str, words: Sequence[str]) -> None:
    """Add the branch that the subcommand `branch` makes, which is its first word that is no option."""
    if all(word in BRANCH_OPTIONS for word in words if word.startswith("-")):
        made.branches.update([word for word in words if not word.startswith("-")][:1])


def add_worktree(made: MadeNames, _subcommand: str, words: Sequence[str]) -> None:
    """Add the worktree that the subcommand `worktree` makes, with its new branch, which has the folder's name when nothing else is named."""
    if words[:1] != ["add"]:
        return
    values = {number + 1 for number, word in enumerate(words) if word in WORKTREE_VALUE_OPTIONS}
    places = [word for number, word in enumerate(words) if number and number not in values and not word.startswith("-")]
    branches = values_after(words, WORKTREE_MAKERS)
    folders = [PurePosixPath(places[0]).name] if places else []
    if not branches and len(places) == 1 and not any(word in DETACHING_OPTIONS for word in words):
        branches = folders
    made.branches.update(branches)
    made.worktrees.update((*folders, *branches))


ADDERS: Dict[str, Callable[[MadeNames, str, Sequence[str]], None]] = {**dict.fromkeys(SWITCH_MAKERS, add_switched), "branch": add_branch, "worktree": add_worktree}


def made_names(texts: Sequence[str]) -> MadeNames:
    """Give the names of the branches and worktrees that some commands make."""
    made = MadeNames()
    for part in (part for text in texts for part in COMMAND_SEPARATOR.split(text)):
        subcommand, *words = git_arguments(part) or [""]
        if subcommand in ADDERS:
            ADDERS[subcommand](made, subcommand, words)
    return made
