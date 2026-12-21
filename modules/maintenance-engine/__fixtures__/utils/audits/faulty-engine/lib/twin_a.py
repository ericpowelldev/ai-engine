"""The first of two files whose functions have the same body."""

# CORE - TWINS ---------------------------------------------------------------- #


def double_positive(rows):
    """Add twice each positive row."""
    result = 0
    for row in rows:
        if row > 0:
            result = result + row * 2
    return result
