"""A file of the faulty engine that cuts a text to a cap, types a cap, only passes a call on, and works on the engine's files at a place of its own finding."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path

from baseline.oven import heat

# CORE - SHELF ---------------------------------------------------------------- #


def label_of(text, limits):
    """Give the label of a loaf."""
    return text[: limits["label_chars"]]


def is_too_long(text):
    """Tell whether a label is too long for the shelf."""
    return len(text) > 400


def warm(settings, module, content):
    """Warm the shelf."""
    return heat(settings, module, content)


def tidy():
    """Print the labels of the shelf."""
    folder = Path(__file__).resolve().parents[1]
    print(warm({}, {}, {}), is_too_long(""), [label_of(path.name, {}) for path in folder.iterdir()])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    tidy()
