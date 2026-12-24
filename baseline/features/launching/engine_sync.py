"""The engine that a project carries as a git submodule: brought to the version that the project records when its clone has not followed, and left as it is when somebody chose another version."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional

from baseline.features.launching.shell_lines import shell_word
from lib.names.names import relative_path

# TYPES ---------------------------------------------------------------- #


class GitProblem(Exception):
    """A reason that git could not do what it was asked."""


# CONSTANTS ---------------------------------------------------------------- #

# The time that one git command may take, so that a network that hangs does not keep a launch waiting.
GIT_TIMEOUT_SECONDS = 120

# The variables that point git at another repository than that of the folder it runs in.
REPOSITORY_VARIABLES = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE")

# The mode by which git records the commit of a submodule, and the stage of an entry of the index that no merge left open.
GITLINK_MODE = "160000"
MERGED_STAGE = "0"

# The digits of a commit that a line shows.
SHOWN_DIGITS = 10

GIT_REASON_MARKS = ("error: ", "fatal: ")

# HELPERS ---------------------------------------------------------------- #


def _reason_of(errors: str) -> str:
    """Give the one line of git's errors that says why it failed."""
    lines = [line.strip() for line in errors.splitlines() if line.strip()]
    for line in lines:
        for mark in GIT_REASON_MARKS:
            if line.startswith(mark):
                return line[len(mark) :].rstrip(":")
    return lines[-1] if lines else "it gave no reason"


def _git(folder: Path, *arguments: str) -> str:
    """Run one git command in a folder, on that folder's own repository, with a time limit and no question, and give its output, or raise GitProblem."""
    environment = {name: value for name, value in os.environ.items() if name not in REPOSITORY_VARIABLES}
    environment.update(GIT_LITERAL_PATHSPECS="1", GIT_TERMINAL_PROMPT="0")
    try:
        done = subprocess.run(
            ["git", *arguments],
            cwd=str(folder),
            env=environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GitProblem(f"git {arguments[0]} could not finish: {error}") from error
    if done.returncode != 0:
        raise GitProblem(f"git {arguments[0]} failed: {_reason_of(done.stderr)}")
    return done.stdout


# CORE - COMMITS ---------------------------------------------------------------- #


def _recorded_commit(folder: Path, engine: str) -> Optional[str]:
    """Give the commit that the project's index records for the engine, or None when the engine is no submodule of it or a merge is still open there."""
    entries = _git(folder, "ls-files", "--stage", "--", engine).splitlines()
    if len(entries) != 1:
        return None
    mode, commit, stage = entries[0].split("\t")[0].split()
    return commit if (mode, stage) == (GITLINK_MODE, MERGED_STAGE) else None


def _present_commit(engine_root: Path) -> str:
    """Give the commit that the engine's own repository is at."""
    prefix, commit = _git(engine_root, "rev-parse", "--show-prefix", "HEAD").splitlines()
    if prefix:
        raise GitProblem(f"{engine_root} is no git repository of its own")
    return commit


def _was_recorded(folder: Path, engine: str, commit: str) -> bool:
    """Tell whether the project's history ever recorded a commit for the engine, on each side of a merge too."""
    log = _git(folder, "log", "--format=", "--raw", "--no-abbrev", "--full-history", "-m", "--ignore-submodules=none", "--", engine)
    return any(commit in line.split("\t")[0].split() for line in log.splitlines() if line.startswith(":"))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def sync_engine(folder: Path, engine_root: Path) -> Optional[str]:
    """Bring the engine of a project folder to the version that the project records, unless somebody chose another. Gives the line that says what was done or why nothing was, or None when there is nothing to do."""
    engine = relative_path(engine_root, folder)
    try:
        recorded = _recorded_commit(folder, engine)
        if recorded is None:
            return None
        present = _present_commit(engine_root)
        if present == recorded:
            return None
        if not _was_recorded(folder, engine, present):
            word = shell_word(engine)
            return (
                f"the engine is at {present[:SHOWN_DIGITS]}, a version that the project never recorded, so it stays. "
                f"In the project folder, record it with: git add {word}, or drop it with: git submodule update --init -- {word}"
            )
        _git(folder, "submodule", "update", "--init", "--", engine)

        # A git configuration can keep `submodule update` from checking out the recorded commit.
        if _present_commit(engine_root) != recorded:
            raise GitProblem(f"git submodule update did not bring the engine to {recorded[:SHOWN_DIGITS]}")
    except GitProblem as problem:
        return f"{problem}, so the present engine stays"
    return f"updated the engine to {recorded[:SHOWN_DIGITS]}, the version that the project records"
