"""An index of made up code in a temporary folder, for the tests of the searches."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Dict, Iterable, List

from baseline.features.modules.module_code import import_module_file

EVIDENCE_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "evidence"

code_units = import_module_file(EVIDENCE_FOLDER / "code_units.py")

# HELPERS ---------------------------------------------------------------- #


def index_of(case: unittest.TestCase, files: Dict[str, str]) -> code_units.CodeIndex:
    """Write files of code into a temporary folder and give their index."""
    temporary = tempfile.TemporaryDirectory()
    case.addCleanup(temporary.cleanup)
    root = Path(temporary.name).resolve()
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return code_units.CodeIndex({root / name: name for name in files}, [root])


def names(units: Iterable[code_units.CodeUnit]) -> List[str]:
    """Give the names of some units."""
    return [unit.name for unit in units]
