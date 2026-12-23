"""A file of the faulty engine that states a default again, types the label of a module and a content-type, swallows an error, reads a second key, and ends the process."""

# IMPORTS ---------------------------------------------------------------- #

import sys

# CORE - OVEN ---------------------------------------------------------------- #


def heat(settings, module, content):
    """Heat the oven for the content of a module."""
    try:
        content["loaf-notes"].sort()
    except Exception:
        pass
    if module.get("name", module.get("title")) == "broken-module":
        sys.exit(3)
    return settings.get("heat_seconds", 60)


HEATED = heat({}, {}, {})
SHOWN: int | None = HEATED
