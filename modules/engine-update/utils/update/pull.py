"""pull.py: pull the newest stable version of the engine into the engine's own folder.

It fetches the tags of the remote `origin`, checks out the newest stable tag `v<breaking>.<added>.<fixed>` when it is newer than the engine's version file, and prints the old and the new version. It refuses, with nothing changed and exit 2, a folder that is not the top of a git repository, a folder with uncommitted changes to tracked files, an unusable version file, a remote that cannot be fetched, and a remote with no stable tag.

Usage: run.sh run <entry name> pull
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from baseline.file_names import ENGINE_ROOT
from baseline.launching.variables import ENGINE_ROOT_VARIABLE
from baseline.modules.engine_version import Version, parse_version, read_engine_version
from baseline.scripts.script_output import USAGE_EXIT_CODE, say

# TYPES ---------------------------------------------------------------- #


class PullRefused(Exception):
    """The engine cannot be pulled, and nothing was changed."""


@dataclass(frozen=True)
class PullResult:
    """What a pull did: the version before, the version after, and whether the folder moved."""

    old: Version
    new: Version
    moved: bool

    @property
    def breaking_changed(self) -> bool:
        """Tell whether the move changed the breaking number."""
        return self.moved and self.old.breaking != self.new.breaking


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "pull"
REMOTE_NAME = "origin"
TAG_PREFIX = "v"
CHANGELOG_FILE_NAME = "changelog.md"
GIT_TIMEOUT_SECONDS = 60

# HELPERS ---------------------------------------------------------------- #


def git(folder: Path, *arguments: str) -> str:
    """Run one git command in a folder with a time limit and no prompt, giving its output, and raise PullRefused when it fails."""
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        done = subprocess.run(
            ["git", *arguments],
            cwd=str(folder),
            env=environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise PullRefused(f"git {arguments[0]} could not finish: {error}") from error
    if done.returncode != 0:
        raise PullRefused(f"git {arguments[0]} failed: {(done.stderr or done.stdout).strip()}")
    return done.stdout


def require_repository_top(folder: Path) -> None:
    """Refuse a folder that is not the top of a git repository."""
    try:
        top = git(folder, "rev-parse", "--show-toplevel").strip()
    except PullRefused as error:
        raise PullRefused(f"{folder} is not a git repository") from error
    if Path(top).resolve() != folder.resolve():
        raise PullRefused(f"{folder} is not the top of a git repository")


def require_clean(folder: Path) -> None:
    """Refuse a folder with uncommitted changes to tracked files."""
    if git(folder, "status", "--porcelain", "--untracked-files=no").strip():
        raise PullRefused(f"{folder} has uncommitted changes")


def version_order(version: Version) -> Tuple[int, int, int]:
    """Give a version's numbers in the order that compares versions."""
    return (version.breaking, version.added, version.fixed)


def stable_versions(tag_names: Sequence[str]) -> Dict[Version, str]:
    """Map each stable version to its tag, leaving out every tag of another form."""
    found: Dict[Version, str] = {}
    for tag in tag_names:
        if not tag.startswith(TAG_PREFIX):
            continue
        try:
            found[parse_version(tag[len(TAG_PREFIX) :])] = tag
        except ValueError:
            continue
    return found


def newest_stable_tag(folder: Path) -> Tuple[Version, str]:
    """Give the highest stable version among the folder's tags, with its tag, refusing when there is none."""
    versions = stable_versions(git(folder, "tag", "--list").split())
    if not versions:
        raise PullRefused(f"the remote {REMOTE_NAME} has no stable version tag")
    newest = max(versions, key=version_order)
    return newest, versions[newest]


def current_version(folder: Path) -> Version:
    """Read the engine's version from its version file, refusing when it is missing or unusable."""
    try:
        return read_engine_version(str(folder))
    except ValueError as error:
        raise PullRefused(str(error)) from error


# CORE - PULL ---------------------------------------------------------------- #


def describe_pull(result: PullResult) -> List[str]:
    """Give the lines that say what a pull did."""
    if not result.moved:
        return [f"Nothing newer than {result.old}: the engine stays at {result.old}."]
    lines = [f"Pulled the engine from {result.old} to {result.new}."]
    if result.breaking_changed:
        lines.append(f"The breaking number changed: {CHANGELOG_FILE_NAME} names what profiles and modules need.")
    return lines


def pull_engine(folder: Path) -> PullResult:
    """Fetch the remote's tags and check out the newest stable version when it is newer than the folder's version file, raising PullRefused with nothing changed when the folder cannot be pulled."""
    folder = Path(folder)
    require_repository_top(folder)
    require_clean(folder)
    old = current_version(folder)
    git(folder, "fetch", "--tags", REMOTE_NAME)
    new, tag = newest_stable_tag(folder)
    if version_order(new) <= version_order(old):
        return PullResult(old=old, new=old, moved=False)
    git(folder, "checkout", "--quiet", tag)
    return PullResult(old=old, new=new, moved=True)


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None) -> int:
    """Pull the engine's own folder and print what happened, or print why it was refused and give 2."""
    argparse.ArgumentParser(prog=SCRIPT_NAME, description="Pull the newest stable version of the engine into its own folder.").parse_args(list(sys.argv[1:] if argv is None else argv))
    environ = os.environ if environ is None else environ
    engine_root = environ.get(ENGINE_ROOT_VARIABLE) or ENGINE_ROOT
    try:
        result = pull_engine(Path(engine_root))
    except PullRefused as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    for line in describe_pull(result):
        print(line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
