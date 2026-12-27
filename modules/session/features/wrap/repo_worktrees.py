"""The worktrees of a repo: their state, their files, when each was last used, and the branches that each one holds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from lib.runs.text_streams import STREAM_ENCODING

from .leftovers import GIT_ENTRY_NAME, Place, SessionTraces, Survey, is_change_known, is_worked_on, name_form, path_key, survey
from .repo_files import read_status
from .repo_git import HEADS, GitError, call_git, count_lone_commits
from .repo_states import Question, RepoState, WorktreeState
from .repo_use import Use, file_uses, is_known_use, log_entries, log_uses, names_made_at, newest, time_of

# CORE - WORKTREE RECORDS ---------------------------------------------------------------- #


def list_worktrees(folder: str) -> List[WorktreeState]:
    """List the worktrees of a repo as git records them, the main one first, raising GitError when git cannot tell them."""
    found: List[WorktreeState] = []
    for line in call_git(folder, ["worktree", "list", "--porcelain"]).split("\n"):
        word, _space, value = line.partition(" ")
        if word == "worktree":
            found.append(WorktreeState(value, is_main=not found))
        elif word == "HEAD":
            found[-1].commit = value
        elif word == "branch":
            found[-1].branch = value[len(HEADS) :]
        elif word == "locked":
            found[-1].is_locked = True
    return found


def record_folders(common: Path) -> Iterator[Tuple[str, Path]]:
    """Yield the path of each linked worktree, as a key, with the folder in which the repo keeps its record of it."""
    try:
        names = os.listdir(common / "worktrees")
    except OSError:
        return
    for name in names:
        record = common / "worktrees" / name
        try:
            pointer = (record / "gitdir").read_text(encoding=STREAM_ENCODING, errors="replace").strip()
        except OSError:
            continue
        yield path_key(os.path.dirname(os.path.join(record, pointer))), record


def interrupted_branches(record: Path) -> List[str]:
    """Give the branches that a worktree is rebasing or bisecting, which it holds although no branch is checked out in it."""
    names = []
    for part in ("rebase-merge/head-name", "rebase-apply/head-name", "BISECT_START"):
        try:
            name = (record / part).read_text(encoding=STREAM_ENCODING, errors="replace").strip()
        except OSError:
            continue
        names.append(name[len(HEADS) :] if name.startswith(HEADS) else name)
    return names


def folder_problem(worktree: WorktreeState, record: Path) -> str:
    """Say why the folder of a worktree cannot be taken for that worktree, or give an empty text. A folder whose parent is missing too can be on a disk that is not there now."""
    path = Path(worktree.path)
    if worktree.is_missing:
        return "" if path.is_absolute() and path.parent.is_dir() else "its folder cannot be reached"
    try:
        pointer = (path / GIT_ENTRY_NAME).read_text(encoding=STREAM_ENCODING, errors="replace").partition("gitdir:")[2].strip()
    except OSError:
        pointer = ""
    return "" if pointer and path_key(path / pointer) == path_key(record) else "its folder is no longer this worktree"


# CORE - WORKTREE FILES ---------------------------------------------------------------- #


def hidden_files(folder: str) -> List[str]:
    """Give the files of a worktree whose changes git was told to overlook, raising GitError when they cannot be listed."""
    marked = [line[2:] for line in call_git(folder, ["ls-files", "-v", "-z"]).split("\0") if line[:1] == "S" or line[:1].islower()]
    return [name for name in marked if os.path.lexists(os.path.join(folder, name))]


def read_worktree_files(worktree: WorktreeState) -> None:
    """Fill in the changed, untracked, and ignored files of a worktree, a folder that is untracked or ignored as a whole being one item, or the problem that kept git from telling them."""
    try:
        status = read_status(worktree.path, "--untracked-files=normal", "--ignored=traditional")
        hidden = hidden_files(worktree.path)
    except GitError as error:
        worktree.problem = str(error)
        return
    worktree.changed, worktree.untracked, worktree.ignored = [*status.changed, *hidden], status.untracked, status.ignored


# CORE - WORKTREES ---------------------------------------------------------------- #


def is_folder_named(traces: SessionTraces, folder: Path, moment: float) -> bool:
    """Tell whether a command of the session that could run at a time names a worktree's folder for more than to read it."""
    return any(is_worked_on(text, name_form(folder.name), is_whole_folder=True) for text in traces.commands_at(moment, with_background=False))


def has_unknown_change(traces: SessionTraces, folder: Path, seen: Survey, since: float) -> bool:
    """Tell whether a file or a folder of a worktree changed since a time and no write or command of the session accounts for it. The commands that name the worktree are looked up once for each second."""
    place = Place(folder.parent, "")
    named: Dict[int, bool] = {}
    for path, modified in (*seen.files, *seen.folders):
        second = int(modified)
        if modified < since:
            continue
        if second not in named:
            named[second] = is_folder_named(traces, folder, modified)
        if not named[second] and not is_change_known(traces, place, path, modified, with_background=False):
            return True
    return False


def has_unknown_use(traces: SessionTraces, folder: Path, logged: List[Use], times: List[Optional[float]], since: float) -> bool:
    """Tell whether git's log of a worktree or the time of one of git's own files shows a use of it since a time that no command of the session accounts for. A command that names the folder also accounts for such a file, which git writes again when it only looks."""
    by_files = [use for moment in times for use in file_uses(moment, logged, ()) if not is_folder_named(traces, folder, use.moment)]
    return any(use.moment >= since and not is_known_use(traces, use) for use in (*logged, *by_files))


def link_problem(folder: Path, links: List[Path]) -> str:
    """Say which link keeps a worktree from being removed, or give an empty text. Git can go through a link and delete what it leads to."""
    if not links:
        return ""
    names = [link.relative_to(folder.parent).as_posix() for link in sorted(links)]
    return f"it has the link {names[0]}{f' and {len(names) - 1} more' if names[1:] else ''}, and its removal could delete what a link leads to"


def judge_worktree_use(worktree: WorktreeState, record: Path, question: Question) -> None:
    """Tell when a linked worktree was last used, whether the session made it, whether an own one has a use within the in-use time that the session does not account for, and whether a link is in it. Its files are left unread when something quicker shows that it is in use."""
    traces, since = question.traces, question.in_use_since
    folder = Path(worktree.path)
    names = [folder.name, worktree.branch]
    entries = log_entries(record / "logs" / "HEAD")
    logged = log_uses(entries, names, names[:1])
    times = [time_of(record / "HEAD"), time_of(record / "index")]
    worktree.last_used = newest(*times, *(moment for _before, moment, _message in entries[-1:]))
    made = names_made_at(traces, time_of(record / "commondir")).worktrees
    worktree.is_own = traces.is_in_name(f"{worktree.path} {worktree.branch}") or any(name_form(name) in made for name in names if name)
    seen = Survey()
    if not worktree.is_missing and not worktree.problem and (worktree.is_own or (worktree.last_used or 0) < since):
        seen = survey(folder, is_repo_top=True)
        worktree.problem = seen.problem or link_problem(folder, seen.links)
        worktree.last_used = newest(worktree.last_used, seen.latest)
    is_recent = worktree.last_used is None or worktree.last_used >= since
    worktree.is_in_use = is_recent and not worktree.is_own
    if is_recent and worktree.is_own:
        worktree.has_unknown_use = worktree.last_used is None or has_unknown_use(traces, folder, logged, times, since) or has_unknown_change(traces, folder, seen, since)


def read_worktrees(state: RepoState, question: Question) -> Dict[str, List[WorktreeState]]:
    """Fill in the worktrees of a repo, and give for each branch the worktrees that hold it, raising GitError when git cannot tell them."""
    records = dict(record_folders(Path(state.common_folder)))
    held: Dict[str, List[WorktreeState]] = {}
    state.worktrees = list_worktrees(state.common_folder)
    for worktree in state.worktrees:
        record = Path(state.common_folder) if worktree.is_main else records.get(path_key(worktree.path))
        for name in filter(None, [worktree.branch, *(interrupted_branches(record) if record else [])]):
            held.setdefault(name, []).append(worktree)
        if not worktree.branch and worktree.commit:
            worktree.lone_commits = count_lone_commits(state.common_folder, worktree.commit)
        if worktree.is_main:
            continue
        worktree.is_missing = not os.path.lexists(worktree.path)
        worktree.problem = folder_problem(worktree, record) if record else "git's record of it was not found"
        if not worktree.is_missing and not worktree.problem:
            read_worktree_files(worktree)
        if record:
            judge_worktree_use(worktree, record, question)
    return held
