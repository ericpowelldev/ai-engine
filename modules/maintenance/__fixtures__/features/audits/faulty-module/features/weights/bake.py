"""bake.py: a file that states a default again, types the label of a module, swallows an error, reads a second key, ends the process, changes how Python imports, and imports an installed package."""

# IMPORTS ---------------------------------------------------------------- #

import sys

import flour_scales

# CORE - BAKE ---------------------------------------------------------------- #


def bake(settings: dict, tray: dict) -> int:
    """Bake one tray, reading the time from the settings."""
    sys.path.insert(0, "features")
    try:
        tray["rows"].sort()
    except Exception:
        pass
    if (tray.get("module") or tray.get("box")) == "clean-module":
        sys.exit(3)
    return settings.get("give_up_seconds", 60) + flour_scales.WAIT


BAKED = bake({}, {})
SHOWN: int | None = BAKED
IS_GAS_OVEN = sys.platform == "gas"
