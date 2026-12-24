"""One run of setup: what every step of it works with, and what it leaves to do."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import List, Mapping

from baseline.features.launching.machine import Machine
from baseline.features.setup.questions import Questions

# TYPES ---------------------------------------------------------------- #


class SetupStopped(Exception):
    """A reason that setup cannot go on, with the line that says it."""


@dataclass
class SetupRun:
    """The process folder as an absolute path, the engine, the machine, its environment, how a person is asked, and each thing that is left to do."""

    process_folder: str
    engine_root: Path
    machine: Machine
    environ: Mapping[str, str]
    questions: Questions
    left_to_do: List[str] = field(default_factory=list)

    def leave(self, line: str) -> None:
        """Note a thing that is left to do, once."""
        if line not in self.left_to_do:
            self.left_to_do.append(line)

    def stop_asking(self) -> None:
        """Ask nothing more in this run, since the person ended the questions."""
        self.questions = replace(self.questions, interactive=False)


# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "setup"
