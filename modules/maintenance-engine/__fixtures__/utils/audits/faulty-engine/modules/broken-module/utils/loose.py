"""loose.py: print a greeting, from a script directly in `utils/`, outside any topic."""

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
