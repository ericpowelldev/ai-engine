"""The run folder of an audit: a new empty folder for the inventory, the ledgers, and the report of one run, and the removal of the older finished runs of the same kind."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import List

from lib.files.files import remove_folder
from lib.names.system_paths import is_link

# CONSTANTS ---------------------------------------------------------------- #

RUN_PREFIX = "run-"

# The inventory of the run, in its folder.
INVENTORY_FILE = "inventory.json"

# The report of the run, in its folder, which only a finished run has.
REPORT_FILE = "report.md"

# HELPERS ---------------------------------------------------------------- #


def _kind_of(folder: Path) -> str:
    """Give the name of a run folder without its last part, which is its own."""
    return folder.name.rpartition("-")[0]


def _is_finished_run(folder: Path) -> bool:
    """Tell whether a folder, and no link to one, holds a run with its report."""
    return folder.is_dir() and not is_link(folder) and (folder / INVENTORY_FILE).is_file() and (folder / REPORT_FILE).is_file()


# CORE - RUN FOLDERS ---------------------------------------------------------------- #


def make_run_folder(base: Path, kind: str = "") -> Path:
    """Make a new empty folder inside a base folder, making the base when it is missing, and give its path. Each call gives a folder of its own, named for the kind of its run when one is given."""
    Path(base).mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f"{RUN_PREFIX}{kind}-" if kind else RUN_PREFIX, dir=str(base)))


def remove_older_runs(run_folder: Path, kept: int) -> List[str]:
    """Remove the finished runs of the kind of a finished run that stand beside it, but the latest ones, so that as many stay as is given, itself among them. Give a line for each that cannot be removed. A run with no report stays, and so does all beside a folder that is not named as a run."""
    own = Path(run_folder).resolve()
    if not own.name.startswith(RUN_PREFIX):
        return []
    others = [folder for folder in own.parent.iterdir() if folder != own and _kind_of(folder) == _kind_of(own) and _is_finished_run(folder)]
    others.sort(key=lambda folder: (folder / REPORT_FILE).stat().st_mtime_ns, reverse=True)
    problems = []
    for folder in others[max(0, kept - 1):]:
        try:
            remove_folder(folder)
        except OSError as error:
            problems.append(f"the older run {folder} was not removed: {type(error).__name__}: {error}")
    return problems
