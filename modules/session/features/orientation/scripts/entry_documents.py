"""entry_documents.py: print the part of the orientation report that lists the entry documents at the root of the folder a session started in.

The arguments are the file names of the entry documents. It prints the introduction line and the absolute path of each named file that exists at the root of the working folder, in the order named, and prints nothing when none exists.

Usage: engine.py run <module path> entry-documents <file name>...
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Optional, Sequence

# CONSTANTS ---------------------------------------------------------------- #

INTRODUCTION = "The entry documents at the root of the folder this session started in. Read each one that is not already in view before the first work that depends on this place:"

# CORE - ENTRY DOCUMENTS ---------------------------------------------------------------- #


def existing_documents(folder: str, names: Sequence[str]) -> List[Path]:
    """List the named files that exist at the root of a folder, each once, in the order named."""
    root = Path(folder)
    return [root / name for name in dict.fromkeys(names) if (root / name).is_file()]


def entry_documents_text(folder: str, names: Sequence[str]) -> str:
    """Give the text of the part: the introduction and one line per existing document, or an empty text when none exists."""
    documents = existing_documents(folder, names)
    return "\n".join([INTRODUCTION] + [f"- {path}" for path in documents]) if documents else ""


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print the part for the working folder and give 0."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        return 0
    text = entry_documents_text(os.getcwd(), arguments)
    if text:
        print(text)
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
