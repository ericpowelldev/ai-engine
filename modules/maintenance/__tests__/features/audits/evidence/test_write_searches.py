"""Tests of the search for the places that code writes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

TESTS_FOLDER = Path(__file__).resolve().parent
EVIDENCE_FOLDER = TESTS_FOLDER.parents[3] / "features" / "audits" / "evidence"

index_case = import_module_file(TESTS_FOLDER / "index_case.py")
write_searches = import_module_file(EVIDENCE_FOLDER / "write_searches.py")

# CONSTANTS ---------------------------------------------------------------- #

SHELF_CODE = """
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Places:
    jar_folder: Path


def save(path, text):
    path.write_text(text)


def clear(rows):
    waiting = []
    waiting.append(rows)
    for row in waiting:
        row.unlink()


def clear_shelf():
    clear("shelf")


def jar_file(folder):
    return folder / "jar.json"


def keep(folder):
    save(jar_file(folder), "x")


def start():
    keep(Path("shelf"))


def store(places: Places):
    save(places.jar_folder / "a", "x")


def choose(base):
    return Places(jar_folder=base / "jars")


def read(path):
    return open(path).read().replace("a", "b")


def tidy(rows):
    rows.remove(1)


def swap(old, new):
    old.replace(new)


def say(stream):
    stream.stdout.write("hi")
"""

# CORE - WRITES ---------------------------------------------------------------- #


class WriteSearchTest(unittest.TestCase):
    def test_who_gives_the_place_of_a_write_is_found_through_functions_paths_and_fields(self) -> None:
        found = index_case.names(write_searches.writing_units(index_case.index_of(self, {"shelf.py": SHELF_CODE})))
        self.assertEqual(found, ["save", "clear", "clear_shelf", "keep", "start", "store", "choose", "swap"])


if __name__ == "__main__":
    unittest.main()
