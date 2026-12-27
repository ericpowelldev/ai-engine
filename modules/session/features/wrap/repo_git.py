"""Calling git for the wrap: a call has a time limit, takes no optional lock, and asks for nothing, and its failure is one line."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import subprocess
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from lib.runs.process_tree import run_within
from lib.runs.text_streams import STREAM_ENCODING

# TYPES ---------------------------------------------------------------- #


class GitError(Exception):
    """A git call that failed or did not finish, with one line on it as its message."""


# CONSTANTS ---------------------------------------------------------------- #

GIT_SECONDS = 20

# The settings that keep a call from starting a watching program, and its output in one form whatever the machine's own settings are.
GIT_WORDS = ("git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.quotePath=false", "-c", "i18n.logOutputEncoding=UTF-8")
# The variables that keep git and what it starts from asking for a password.
QUIET_VARIABLES = {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never", "GCM_INTERACTIVE": "never", "LC_ALL": "C"}
# The variables that would point git to another repo than the one of its folder.
REPO_VARIABLES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_NAMESPACE", "GIT_PREFIX")

HEADS = "refs/heads/"
REMOTES = "refs/remotes/"

ADDRESS_LOGIN = re.compile(r"://[^/@\s]*@")

# HELPERS ---------------------------------------------------------------- #


def git_environment() -> Dict[str, str]:
    """Give the environment of a git call, which reads the repo of its folder and never asks."""
    environment = {name: value for name, value in os.environ.items() if name not in REPO_VARIABLES}
    return {**environment, **QUIET_VARIABLES}


def failure_line(words: Sequence[str], output: str) -> str:
    """Give one line on a git call that failed, with no login in an address."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    told = next((line for line in lines if line.startswith(("fatal:", "error:"))), lines[0] if lines else "no reason given")
    return f"git {words[0]} failed: {ADDRESS_LOGIN.sub('://', told)}"


def short_name(reference: str) -> str:
    """Give the name of a branch without the folder that its reference is in."""
    return re.sub(f"^(?:{HEADS}|{REMOTES})", "", reference)


# CORE - GIT CALLS ---------------------------------------------------------------- #


def call_git(folder: str, words: Sequence[str], seconds: float = GIT_SECONDS, name: str = "", variables: Optional[Mapping[str, str]] = None) -> str:
    """Run git in a folder under a time limit and give its output, raising GitError with one line when it fails."""
    name = name or words[0]
    try:
        done = run_within([*GIT_WORDS, "-C", folder, *words], seconds, env={**git_environment(), **(variables or {})}, encoding=STREAM_ENCODING, errors="replace")
    except subprocess.TimeoutExpired:
        raise GitError(f"git {name} did not finish in {seconds:g} seconds") from None
    except (OSError, ValueError) as error:
        raise GitError(f"git {name} could not run: {error}") from error
    if done.returncode != 0:
        raise GitError(failure_line([name], done.stderr or done.stdout))
    return done.stdout


def git_or_none(folder: str, *words: str) -> Optional[str]:
    """Give the output of a git call, or None when it fails."""
    try:
        return call_git(folder, words)
    except GitError:
        return None


def git_lines(folder: str, *words: str) -> List[str]:
    """Give the lines of a git call's output that are not empty, or none when it fails."""
    return [line for line in (git_or_none(folder, *words) or "").split("\n") if line]


def count_lone_commits(folder: str, commit: str, but_for: Iterable[str] = ()) -> Optional[int]:
    """Count the commits of a commit's history that no tag, no remote branch, and no local branch but the named ones has, or None when they cannot be counted."""
    others = [f"--exclude={name}" for name in but_for]
    text = git_or_none(folder, "rev-list", "--count", commit, "--not", *others, "--branches", "--remotes", "--tags")
    return int(text) if text and text.strip().isdigit() else None
