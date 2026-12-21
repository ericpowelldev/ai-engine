"""report_format.py: the number and table formats that the two usage reports share."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List

# HELPERS ---------------------------------------------------------------- #


def whole(number: float) -> str:
    """Give a number rounded to a whole number, with thousands separators."""
    return f"{round(number):,}"


def share(part: float, total: float) -> str:
    """Give a part of a total as a percentage, or a dash when the total is zero."""
    return f"{part / total:.0%}" if total else "-"


def mean(numbers: List[float]) -> float:
    """Give the mean of some numbers, or zero when there are none."""
    return sum(numbers) / len(numbers) if numbers else 0


def render_table(rows: List[List[str]]) -> List[str]:
    """Align rows of cells into plain text lines: the first column on the left, the others on the right."""
    widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    return ["  ".join(cell.ljust(width) if index == 0 else cell.rjust(width) for index, (cell, width) in enumerate(zip(row, widths))).rstrip() for row in rows]
