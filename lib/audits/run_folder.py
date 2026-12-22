"""The run folder of an audit: a new empty folder for the inventory, the ledgers, and the verdicts of one run."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
from pathlib import Path

# CONSTANTS ---------------------------------------------------------------- #

RUN_PREFIX = "run-"

# The inventory of the run, in its folder.
INVENTORY_FILE = "inventory.json"

# CORE - RUN FOLDERS ---------------------------------------------------------------- #


def make_run_folder(base: Path) -> Path:
    """Make a new empty folder inside a base folder, making the base when it is missing, and give its path. Each call gives a folder of its own."""
    Path(base).mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=RUN_PREFIX, dir=str(base)))
