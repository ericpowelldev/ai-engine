"""The engine's version in three numbers: parsing it, reading it from the engine's version file, and comparing the breaking numbers of two."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from baseline.file_names import ENGINE_VERSION_FILE_NAME
from lib.files.files import NotAnObjectError, read_json_object

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class Version:
    """A version in three numbers."""

    breaking: int
    added: int
    fixed: int

    def __str__(self) -> str:
        return f"{self.breaking}.{self.added}.{self.fixed}"


# CONSTANTS ---------------------------------------------------------------- #

VERSION_PATTERN = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")

# CORE - ENGINE VERSION ---------------------------------------------------------------- #


def parse_version(text: object) -> Version:
    """Parse `<breaking>.<added>.<fixed>`, raising ValueError for any other text."""
    match = VERSION_PATTERN.match(text) if isinstance(text, str) else None
    if match is None:
        raise ValueError(f"not a version of three numbers: {text!r}")
    return Version(*(int(part) for part in match.groups()))


def read_engine_version(engine_root: str) -> Version:
    """Read the engine's version from the version file at an engine's root, raising ValueError when the file is missing or unusable."""
    path = Path(engine_root) / ENGINE_VERSION_FILE_NAME
    try:
        data = read_json_object(path)
    except NotAnObjectError as error:
        raise ValueError(f"{path} does not hold an object") from error
    except (OSError, ValueError) as error:
        raise ValueError(f"cannot read the engine's version from {path}: {error}") from error
    return parse_version(data.get("version"))


def same_breaking(first: Version, second: Version) -> bool:
    """Tell whether two versions share a breaking number."""
    return first.breaking == second.breaking
