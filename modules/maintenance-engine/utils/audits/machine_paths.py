"""The audit `machine_paths`: each line of the engine's text files, fixtures included, that holds the path of a home or user folder, or a value of the machine that runs the audit."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Sequence

from lib.audits.findings import Finding
from lib.audits.inventory import read_lines
from lib.files.python_file import load_python_file

engine_context = load_python_file(Path(__file__).resolve().parent / "engine_context.py", once=True)
EngineContext = engine_context.EngineContext
MachineValue = engine_context.MachineValue
engine_files = load_python_file(Path(__file__).resolve().parent / "engine_files.py", once=True)
list_engine_files = engine_files.list_engine_files
relative_name = engine_files.relative_name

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


# CORE - MACHINE PATHS ---------------------------------------------------------------- #


def host_values(host: object) -> List[MachineValue]:
    """Give a host name and its first label as values to search for, when they are specific to a machine."""
    if not isinstance(host, str):
        return []
    lowered = host.strip().lower()
    texts = dict.fromkeys([lowered, lowered.split(".", 1)[0]])
    return [MachineValue("the host name of the machine that runs the audit", text, True) for text in texts if len(text) >= MIN_MACHINE_VALUE_LENGTH and text not in GENERIC_HOSTS]


def run(context: EngineContext) -> List[Finding]:
    """Report each line of the engine's text files, fixtures included, that holds the path of a home or user folder, or a value of the machine."""
    findings: List[Finding] = []
    for path in list_engine_files(context.root, with_fixtures=True, limits=context.limits):
        for number, line in enumerate(read_lines(path), start=1):
            for message in path_messages(line) + machine_messages(line, context.machine_values):
                findings.append(Finding(AUDIT_NAME, relative_name(context.root, path), number, message))
    return findings
