"""script.py: print a greeting."""

# CORE - GREETING ---------------------------------------------------------------- #


def greeting() -> str:
    """Give the greeting."""
    return "hello"


def main() -> None:
    """Print the greeting."""
    print(greeting())


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    main()
