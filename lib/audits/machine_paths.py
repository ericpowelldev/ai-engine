"""The audit `machine_paths`: each line of text files that holds the path of a home or user folder, or a value of the machine that runs the audit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines, relative_name

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class MachineValue:
    """A value of the machine that runs the audit, to search for: what it is, its text, and whether the search ignores case."""

    description: str
    text: str
    ignores_case: bool


# CONSTANTS ---------------------------------------------------------------- #

AUDIT_NAME = "machine_paths"

# The made-up folder that the engine's own tests use, written with forward slashes.
ALLOWED_PATHS = frozenset({"C:/Users/someone"})

# A host name shorter than this would match ordinary words, so it is never searched for.
MIN_MACHINE_VALUE_LENGTH = 6
GENERIC_HOSTS = frozenset({"localhost"})

HOME_PATH_PATTERN = re.compile(r"(?<![\w.-])((?:[A-Za-z]:)?[\\/]+(?i:users|home)[\\/]+[^\\/\s\"'`<>{}$:*?|()\[\]]+)")

# HELPERS ---------------------------------------------------------------- #


def normalized_path(text: str) -> str:
    """Write a path with single forward slashes."""
    return re.sub(r"[\\/]+", "/", text)


def path_messages(line: str) -> List[str]:
    """Give a message for each home or user folder on the line that is not allowed."""
    return ["the path of a home or user folder" for found in HOME_PATH_PATTERN.findall(line) if normalized_path(found) not in ALLOWED_PATHS]


def machine_messages(line: str, values: Sequence[MachineValue]) -> List[str]:
    """Give a message for each value of the machine that the line holds, each once."""
    lowered = line.lower()
    messages = [f"holds {value.description}" for value in values if (value.text in lowered if value.ignores_case else value.text in line)]
    return list(dict.fromkeys(messages))


def host_values(host: object) -> List[MachineValue]:
    """Give a host name and its first label as values to search for, when they are specific to a machine."""
    if not isinstance(host, str):
        return []
    lowered = host.strip().lower()
    texts = dict.fromkeys([lowered, lowered.split(".", 1)[0]])
    return [MachineValue("the host name of the machine that runs the audit", text, True) for text in texts if len(text) >= MIN_MACHINE_VALUE_LENGTH and text not in GENERIC_HOSTS]


# CORE - MACHINE PATHS ---------------------------------------------------------------- #


def machine_path_findings(files: Sequence[Path], folder: Path, machine_values: Sequence[MachineValue]) -> List[Finding]:
    """Report each line of the files that holds the path of a home or user folder, or a value of the machine, with each path relative to the folder."""
    return [
        Finding(AUDIT_NAME, relative_name(folder, path), number, message)
        for path in files
        for number, line in enumerate(read_lines(path), start=1)
        for message in path_messages(line) + machine_messages(line, machine_values)
    ]
