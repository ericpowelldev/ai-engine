"""twin.py: the other file with a function body that is repeated."""


def twice_the_gains(items: list) -> int:
    """Add twice each item above zero."""
    total = 0
    for item in items:
        if item > 0:
            total = total + item * 2
    return total
