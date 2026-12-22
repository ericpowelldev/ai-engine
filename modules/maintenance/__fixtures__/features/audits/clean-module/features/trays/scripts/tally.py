"""tally.py: print how many loaves a tray holds."""

# CORE - TALLY ---------------------------------------------------------------- #


def loaves_per_tray(rows: int, columns: int) -> int:
    """Give the number of loaves on a tray of rows and columns."""
    return rows * columns


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    print(loaves_per_tray(2, 3))
