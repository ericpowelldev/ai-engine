"""What every scripted audit of the engine receives: the engine audited, the files and folders that limit the run, and the values of the machine that runs the audit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class MachineValue:
    """A value of the machine that runs the audit, to search for: what it is, its text, and whether the search ignores case."""

    description: str
    text: str
    ignores_case: bool


@dataclass(frozen=True)
class EngineContext:
    """The inputs of an audit: the root of the engine audited, the files and folders that limit the run (none means no limit), and the machine's values."""

    root: Path
    limits: Tuple[Path, ...] = ()
    machine_values: Tuple[MachineValue, ...] = ()
