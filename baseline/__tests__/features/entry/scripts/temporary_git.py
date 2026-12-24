"""Real git for a test: its environment, which reads no configuration of the machine and allows a submodule from a folder, and the calls that make a temporary repository and commit in it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Dict, Mapping

# CONSTANTS ---------------------------------------------------------------- #

TIMEOUT_SECONDS = 60

# The folders of the system's own programs, where a test whose path holds only its fake programs finds git.
SYSTEM_PATH = os.environ.get("PATH", os.defpath)

GIT_CONFIGURATION = """[user]
    name = Test Author
    email = author@example.com
[init]
    defaultBranch = main
[gc]
    auto = 0
[maintenance]
    auto = false
[protocol "file"]
    allow = always
"""

# CORE - TEMPORARY REPOSITORIES ---------------------------------------------------------------- #


def git_environment(base: Path) -> Dict[str, str]:
    """Write the git configuration of a test into its base folder, and give the variables that make git read only that one and find no repository above the base folder."""
    file = base / "gitconfig"
    file.write_text(GIT_CONFIGURATION, encoding="utf-8")
    return {"GIT_CONFIG_GLOBAL": str(file), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": str(base)}


def git(folder: Path, *arguments: str, environment: Mapping[str, str]) -> str:
    """Run git in a folder and give its output, or fail the test when git fails."""
    done = subprocess.run(
        ["git", *arguments],
        cwd=str(folder),
        env={**os.environ, "PATH": SYSTEM_PATH, **environment},
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=TIMEOUT_SECONDS,
    )
    if done.returncode != 0:
        raise AssertionError(f"git {arguments} failed: {done.stderr}")
    return done.stdout.strip()


def make_repository(folder: Path, environment: Mapping[str, str]) -> None:
    """Make a folder a git repository."""
    folder.mkdir(parents=True, exist_ok=True)
    git(folder, "init", "--quiet", environment=environment)


def commit_all(folder: Path, environment: Mapping[str, str]) -> str:
    """Commit everything in a repository as it is, and give the commit."""
    git(folder, "add", "--all", environment=environment)
    git(folder, "commit", "--quiet", "--message", "a change", environment=environment)
    return git(folder, "rev-parse", "HEAD", environment=environment)
