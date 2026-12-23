"""Tests of the search for what reads a project's folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

TESTS_FOLDER = Path(__file__).resolve().parent
EVIDENCE_FOLDER = TESTS_FOLDER.parents[3] / "features" / "audits" / "evidence"

index_case = import_module_file(TESTS_FOLDER / "index_case.py")
project_searches = import_module_file(EVIDENCE_FOLDER / "project_searches.py")

# CONSTANTS ---------------------------------------------------------------- #

GARDEN_CODE = """
import os
from dataclasses import dataclass


@dataclass
class Garden:
    folder: str
    label: str


def notes(folder):
    return folder / "notes.md"


def read(project_folder):
    return notes(project_folder)


def here():
    return os.getcwd()


def find():
    return Garden(here(), "x")


def beds(garden: Garden):
    return os.path.join(garden.folder, "beds")


def title(garden: Garden):
    return garden.label


def other(shelf):
    return shelf / "a"


def label(project):
    return project.name


def reachable(project_folder):
    return ["a", project_folder]
"""

# CORE - PROJECTS ---------------------------------------------------------------- #


class ProjectSearchTest(unittest.TestCase):
    def test_a_path_from_a_project_s_folder_is_found_through_arguments_results_and_fields(self) -> None:
        found = index_case.names(project_searches.project_reading_units(index_case.index_of(self, {"garden.py": GARDEN_CODE})))
        self.assertEqual(found, ["notes", "here", "beds", "reachable"])


if __name__ == "__main__":
    unittest.main()
