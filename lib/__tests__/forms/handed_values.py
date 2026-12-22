"""A stand-in for the handed values that the form tests read, with the `get` of the real ones."""

# TYPES ---------------------------------------------------------------- #


class Handed:
    """Anything with `get`: the values handed under each name."""

    def __init__(self, values: dict) -> None:
        self.values = values

    def get(self, name: str):
        """Give the values handed under a name."""
        return self.values.get(name, [])
