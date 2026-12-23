"""tidy.py: a script that works on the engine's files at a place of its own finding.

Usage: engine.py run <module path> tidy
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path

from baseline.file_names import ENGINE_ROOT

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> int:
    """Print the names of the engine's folders."""
    print([path.name for path in Path(ENGINE_ROOT).iterdir()])
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
