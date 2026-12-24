"""sync_engine.py: bring the engine that a project carries as a git submodule to the version that the project records. A project's launcher calls it before the launch.

Usage: engine.py sync-engine --folder <project folder>

It updates the engine only when the engine is at a version that the project recorded earlier or on another side of a merge, and leaves any other version with a line that says how to record it or drop it. Whatever git cannot do gets one line, and the present engine stays. It exits 0 in each of these cases, so that the launch goes on.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from baseline.file_names import ENGINE_ROOT
from baseline.features.entry.script_output import say
from baseline.features.launching.engine_sync import sync_engine

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "sync-engine"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Read the command line of `sync-engine`, and refuse a project folder that is no folder."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Bring a project's own engine to the version that the project records.", allow_abbrev=False)
    parser.add_argument("--folder", required=True, help="the project folder, which holds the engine as a git submodule")
    arguments = parser.parse_args(argv)
    if not Path(arguments.folder).is_dir():
        parser.error(f"the project folder {arguments.folder} is not a folder")
    return arguments


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, engine_root: Optional[str] = None) -> int:
    """Sync the engine of a project folder, and print what was done or why nothing was."""
    arguments = parse_arguments(argv)
    line = sync_engine(Path(arguments.folder), Path(engine_root or ENGINE_ROOT))
    if line:
        say(SCRIPT_NAME, line)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
