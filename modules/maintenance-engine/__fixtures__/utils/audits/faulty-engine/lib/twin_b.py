"""The second of two files whose functions have the same body."""

# CORE - TWINS ---------------------------------------------------------------- #


def twice_the_gains(items):
    """Add twice each item above zero."""
    total = 0
    for item in items:
        if item > 0:
            total = total + item * 2
    return total
