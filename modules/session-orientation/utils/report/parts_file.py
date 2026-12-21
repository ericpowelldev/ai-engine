"""The parts file of the orientation report in the wired folder: its path, its text, and reading it back. The wiring writes it, and the start of a session reads it."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List

from lib.forms.orientation_report_part import orientation_report_part_problem
from lib.names.names import module_file_path

# TYPES ---------------------------------------------------------------- #


class PartsFileError(ValueError):
    """The parts file is missing or does not hold the parts of the report."""


@dataclass(frozen=True)
class ReportParts:
    """What the wiring settled for the report: the parts in order, the names of the parts that show (empty for all), and the size limit of a part (zero for none)."""

    parts: List[dict] = field(default_factory=list)
    shown_parts: List[str] = field(default_factory=list)
    part_chars: int = 0


# CONSTANTS ---------------------------------------------------------------- #

# The parts file, under a folder named for this module's key in the wired folder.
PARTS_FILE_NAME = "report-parts.json"

# HELPERS ---------------------------------------------------------------- #


def _is_text_list(value: Any) -> bool:
    """Tell whether a value is a list of texts."""
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


# CORE - PARTS FILE ---------------------------------------------------------------- #


def parts_file_path(module_key: str) -> str:
    """Give the path of the parts file relative to the wired folder."""
    return module_file_path(module_key, PARTS_FILE_NAME)


def render_parts(report_parts: ReportParts) -> str:
    """Give the text of the parts file."""
    data = {"parts": report_parts.parts, "shown_parts": report_parts.shown_parts, "part_chars": report_parts.part_chars}
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def read_parts(path: Path) -> ReportParts:
    """Read the parts file, raising PartsFileError when it is missing or unusable. A part that is not in the form of a part is left out."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PartsFileError(f"{path} cannot be read: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("parts"), list):
        raise PartsFileError(f"{path} does not hold the parts of the report")
    parts = [part for part in data["parts"] if orientation_report_part_problem(part) is None]
    shown = data.get("shown_parts")
    chars = data.get("part_chars")
    return ReportParts(parts, list(shown) if _is_text_list(shown) else [], chars if isinstance(chars, int) and not isinstance(chars, bool) else 0)
