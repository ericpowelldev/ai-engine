"""What several audits read from the text of a document."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import List, Sequence, Tuple

from lib.documents.fences import fenced_line_indexes

# CONSTANTS ---------------------------------------------------------------- #

BACKTICKED = re.compile(r"`([^`\n]+)`")

# HELPERS ---------------------------------------------------------------- #


def lines_outside_fences(lines: Sequence[str]) -> List[Tuple[int, str]]:
    """Give the number and the text of each line of a document outside its code fences."""
    fenced = fenced_line_indexes(lines)
    return [(index + 1, line) for index, line in enumerate(lines) if index not in fenced]
