"""A fixture check: every label it is given lacks a year."""

# IMPORTS ---------------------------------------------------------------- #

import sys

# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main() -> int:
    """Report the finding and give the code of a finding."""
    print("The label has no year.")
    return 2


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main())
