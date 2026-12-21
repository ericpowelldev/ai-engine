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
CODE_SUFFIXES = (".py", ".sh")
DOCUMENT_SUFFIXES = (".md",)
FIXTURES_FOLDER = "__fixtures__"
SKIPPED_FOLDERS = frozenset({CACHE_FOLDER, "node_modules"})
TESTS_FOLDER = "__tests__"
TEXT_SUFFIXES = (".cfg", ".css", ".html", ".ini", ".js", ".json", ".md", ".py", ".sh", ".toml", ".ts", ".tsv", ".txt", ".yaml", ".yml")

# CORE - FILES ---------------------------------------------------------------- #


def list_text_files(
    folder: Path,
    suffixes: Iterable[str] = TEXT_SUFFIXES,
    with_fixtures: bool = False,
    with_tests: bool = True,
    left_out: Sequence[Path] = (),
) -> List[Path]:
    """List the files of a folder with one of the suffixes in path order, never entering caches, hidden folders, or the folders left out, and entering tests and fixtures only when asked."""
    wanted = tuple(suffixes)
    skipped = {Path(path) for path in left_out}
    files: List[Path] = []
    for current, folders, names in os.walk(folder):
        here = Path(current)
        folders[:] = sorted(name for name in folders if _is_entered(here / name, with_fixtures, with_tests, skipped))
        files.extend(here / name for name in sorted(names) if name.endswith(wanted))
    return files


def _is_entered(folder: Path, with_fixtures: bool, with_tests: bool, left_out: set) -> bool:
    """Tell whether a folder is read: not a cache or a hidden folder, not left out, and a tests or fixtures folder only when asked."""
    name = folder.name
    if name in SKIPPED_FOLDERS or name.startswith(".") or folder in left_out:
        return False
    if name == TESTS_FOLDER:
        return with_tests
    return with_fixtures if name == FIXTURES_FOLDER else True


def relative_name(folder: Path, path: Path) -> str:
    """Give the path of a file inside a folder, with forward slashes."""
    return Path(path).relative_to(folder).as_posix()


def list_audited_files(
    folder: Path,
    suffixes: Optional[Iterable[str]] = AUDITED_SUFFIXES,
    skip_tests: bool = False,
    left_out: Sequence[Path] = (),
) -> List[Path]:
    """List the files of a folder with one of the suffixes (every file when `suffixes` is None), each folder's own files in name order before its subfolders', leaving out caches, hidden folders, fixtures, the folders left out, and with `skip_tests` the tests."""
    skipped = {CACHE_FOLDER, FIXTURES_FOLDER} | ({TESTS_FOLDER} if skip_tests else set())
    skipped_folders = {Path(path) for path in left_out}
    wanted = None if suffixes is None else tuple(suffixes)
    files: List[Path] = []
    for current, folders, names in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in skipped and not name.startswith(".") and Path(current) / name not in skipped_folders)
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


def folder_inventory(folder: Path, name: str, items: Sequence[dict], area_chars: int, left_out: Sequence[Path] = ()) -> dict:
    """Build the inventory of a folder: its audited files, tests included and fixtures and the folders left out not, split into areas, each with every item."""
    files = read_audited_files(folder, list_audited_files(folder, left_out=left_out))
    return build_inventory(folder, name, files, list(items), area_chars)


def write_inventory(inventory: dict, out: Optional[Path]) -> None:
    """Write an inventory as JSON to the file given, or to standard output when none is."""
    text = render_json_object(inventory)
    if out is None:
        sys.stdout.write(text)
    else:
        write_whole(Path(out), text)
