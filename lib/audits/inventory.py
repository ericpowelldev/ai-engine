"""The inventory of an audit: the files of a module that the audits read, and the audit items that judge it, split into areas."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from lib.audits.areas import area_id, split_into_areas
from lib.files.files import render_json_object, write_whole
from lib.forms.audit_items import AUDIT_ITEM_FIELDS

# CONSTANTS ---------------------------------------------------------------- #

AUDITED_SUFFIXES = (".json", ".md", ".py", ".sh")
CACHE_FOLDER = "__pycache__"
FIXTURES_FOLDER = "__fixtures__"
TESTS_FOLDER = "__tests__"

# CORE - FILES ---------------------------------------------------------------- #


def list_audited_files(folder: Path, suffixes: Optional[Iterable[str]] = AUDITED_SUFFIXES, skip_tests: bool = False) -> List[Path]:
    """List the files of a folder with one of the suffixes (every file when `suffixes` is None), each folder's own files in name order before its subfolders', leaving out caches, hidden folders, fixtures, and with `skip_tests` the tests."""
    skipped = {CACHE_FOLDER, FIXTURES_FOLDER} | ({TESTS_FOLDER} if skip_tests else set())
    wanted = None if suffixes is None else tuple(suffixes)
    files: List[Path] = []
    for current, folders, names in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in skipped and not name.startswith("."))
        files.extend(Path(current) / name for name in sorted(names) if wanted is None or name.endswith(wanted))
    return files


def read_lines(path: Path) -> List[str]:
    """Read a file as lines, giving no lines when it cannot be read."""
    try:
        return Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return []


def read_audited_files(folder: Path, paths: Sequence[Path]) -> List[Tuple[str, str]]:
    """Read each file as (path relative to the folder, text), in the order given, with an unreadable file as an empty text."""
    files: List[Tuple[str, str]] = []
    for path in paths:
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        files.append((Path(path).relative_to(folder).as_posix(), text))
    return files


# CORE - ITEMS ---------------------------------------------------------------- #


def item_id(source: str, name: str) -> str:
    """Give the id of an audit item: the module that brings it, and its name."""
    return f"{source}:{name}"


def inventory_items(items: Iterable[dict], source: str) -> List[dict]:
    """Give the audit items of one source as the inventory lists them: an `id`, each field of an item, and the `source`."""
    return [{"id": item_id(source, item["name"]), **{field: item[field] for field in AUDIT_ITEM_FIELDS}, "source": source} for item in items]


# CORE - INVENTORY ---------------------------------------------------------------- #


def build_inventory(folder: Path, name: str, files: Sequence[Tuple[str, str]], items: List[dict], area_chars: int) -> dict:
    """Split the files into areas of at most `area_chars` characters and give each area every item."""
    areas = split_into_areas(files, area_chars)
    return {
        "module": name,
        "folder": str(folder),
        "area_chars": area_chars,
        "areas": [
            {"id": area_id(number), "chars": sum(segment.chars for segment in segments), "files": [asdict(segment) for segment in segments], "items": items}
            for number, segments in enumerate(areas, start=1)
        ],
    }


def folder_inventory(folder: Path, name: str, items: Sequence[dict], area_chars: int) -> dict:
    """Build the inventory of a folder: its audited files, tests included and fixtures left out, split into areas, each with every item."""
    files = read_audited_files(folder, list_audited_files(folder))
    return build_inventory(folder, name, files, list(items), area_chars)


def write_inventory(inventory: dict, out: Optional[Path]) -> None:
    """Write an inventory as JSON to the file given, or to standard output when none is."""
    text = render_json_object(inventory)
    if out is None:
        sys.stdout.write(text)
    else:
        write_whole(Path(out), text)
