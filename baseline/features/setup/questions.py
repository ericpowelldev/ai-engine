"""The questions that setup asks in a terminal, and the end of the input as a reason to stop."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import getpass
import sys
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

# TYPES ---------------------------------------------------------------- #


class QuestionsStopped(Exception):
    """The person ended the questions, by an interrupt or by the end of the input."""


@dataclass(frozen=True)
class Questions:
    """How a person is asked: whether one is there to answer, what reads a line, and what reads a secret without showing it."""

    interactive: bool
    read_line: Callable[[str], str] = input
    read_secret: Callable[[str], str] = getpass.getpass

    def ask_text(self, prompt: str) -> str:
        """Ask for one line, without the spaces around it."""
        return _read(self.read_line, prompt).strip()

    def ask_secret(self, prompt: str) -> str:
        """Ask for a line that is not shown."""
        return _read(self.read_secret, prompt)

    def ask_yes(self, question: str) -> bool:
        """Ask a question of yes or no, where an empty answer is yes."""
        while True:
            answer = self.ask_text(f"{question} [Y/n] ").lower()
            if answer in YES_ANSWERS or answer in NO_ANSWERS:
                return answer in YES_ANSWERS

    def ask_choice(self, options: Sequence[str], empty_means: str = "") -> Optional[int]:
        """Show numbered options and give the place of the one chosen, or None for an empty answer when that has a meaning."""
        for number, option in enumerate(options, start=1):
            print(f"  {number}. {option}")
        while True:
            answer = self.ask_text(f"Number, or Enter for {empty_means}: " if empty_means else "Number: ")
            if not answer and empty_means:
                return None
            if answer in map(str, range(1, len(options) + 1)):
                return int(answer) - 1


# CONSTANTS ---------------------------------------------------------------- #

YES_ANSWERS = ("", "y", "yes")
NO_ANSWERS = ("n", "no")

# HELPERS ---------------------------------------------------------------- #


def _read(reader: Callable[[str], str], prompt: str) -> str:
    """Read one answer, and stop the questions at an interrupt or at the end of the input."""
    try:
        return reader(prompt)
    except (EOFError, KeyboardInterrupt) as error:
        print()
        raise QuestionsStopped() from error


# CORE - TERMINAL QUESTIONS ---------------------------------------------------------------- #


def terminal_questions() -> Questions:
    """Give the questions of this process, which has a terminal only when its input and its output both are one."""
    return Questions(sys.stdin.isatty() and sys.stdout.isatty())
