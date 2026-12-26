"""Making a link in a test, on every system."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import unittest
from pathlib import Path
from typing import Union

# CORE - LINKS ---------------------------------------------------------------- #


def make_link(target: Union[str, Path], link: Union[str, Path]) -> None:
    """Make a link to a file or a folder. Where Windows refuses the account a symbolic link, a folder gets a junction, which needs no right, and a test that links to a file is skipped."""
    try:
        os.symlink(target, link, target_is_directory=os.path.isdir(target))
    except OSError:
        if os.name != "nt":
            raise
        if not Path(target).is_dir():
            raise unittest.SkipTest("Windows refuses this account a symbolic link to a file") from None
        import _winapi

        _winapi.CreateJunction(os.path.abspath(target), os.path.abspath(link))
