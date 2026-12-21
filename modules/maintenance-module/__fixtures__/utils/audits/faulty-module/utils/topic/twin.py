"""twin.py: a file with a function whose body another file repeats."""


def double_positive(rows: list) -> int:
    """Add twice each positive row."""
    result = 0
    for row in rows:
        if row > 0:
            result = result + row * 2
    return result
