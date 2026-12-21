"""engine_word.py: run one of the engine's entry script words that creating a profile needs, from this module's script.

The words are `create-profile`, `register`, `load-order`, and `wire`, each with the arguments it takes. `wire` takes the session's profile, brand, and project profile for each option the arguments leave out.

Usage: engine.py run <module path> engine-word <word> [arguments...]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from typing import Optional, Sequence

from lib.runs.entry_words import run_entry_word

# CONSTANTS ---------------------------------------------------------------- #

ALLOWED_WORDS = ("create-profile", "load-order", "register", "wire")

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the word that the arguments start with."""
    return run_entry_word(ALLOWED_WORDS, sys.argv[1:] if argv is None else argv)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
