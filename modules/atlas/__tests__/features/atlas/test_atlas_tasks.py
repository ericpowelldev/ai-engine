"""Tests of the atlas's tasks: its status report, its task board, and the check of the task tree, on folders of a temporary atlas."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

MODULE_FOLDER = Path(__file__).resolve().parents[3]
CODE_FOLDER = MODULE_FOLDER / "features" / "atlas"

atlas_tasks = import_module_file(CODE_FOLDER / "atlas_tasks.py")
atlas_status = atlas_tasks.atlas_status
render_task_board = atlas_tasks.render_task_board
read_tasks = atlas_tasks.read_tasks
task_tree_problems = atlas_tasks.task_tree_problems

# CONSTANTS ---------------------------------------------------------------- #

STATUSES = ["ready", "done"]

# CORE - TESTS ---------------------------------------------------------------- #


class AtlasTasksTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.atlas = Path(temporary.name).resolve() / "shop"
        self.atlas.mkdir()

    def write_card(self, relative: str, status: str) -> None:
        """Write a task's card with a status."""
        card = self.atlas / "work" / relative / atlas_tasks.CARD_NAME
        card.parent.mkdir(parents=True)
        card.write_text(f"# Task\n\n- **Status:** {status}\n", encoding="utf-8")

    def test_the_status_counts_each_status_and_an_unknown_one_and_names_the_outside_records(self) -> None:
        self.write_card("1 bake", "ready")
        self.write_card("2 launch/1 open", "done")
        self.write_card("3 sweep", "someday")
        records = {"tasks": {"store": "local", "path": "work"}, "plans": {"store": "outside", "where": "A board", "form": "Cards"}}
        status = atlas_status(self.atlas, "", STATUSES, records).splitlines()
        self.assertIn("Project: shop", status)
        self.assertIn("Tasks: 3", status)
        self.assertIn("- not a known status: 1", status)
        self.assertIn("Next: 1 bake", status)
        self.assertIn("Outside: plans: A board (Cards)", status)

    def test_the_task_board_nests_the_tasks_of_an_epic_and_says_when_there_are_none(self) -> None:
        self.assertIn("- No tasks yet.", render_task_board([], STATUSES))
        self.write_card("2 launch/1 open", "ready")
        board = render_task_board(read_tasks(self.atlas / "work"), STATUSES)
        self.assertIn("- 2 launch\n  - 1 open: ready", board)
        self.assertIn("- 2/1 open", board.split("## All tasks")[0])

    def test_the_structure_check_reports_a_numbered_folder_whose_name_is_not_in_the_form(self) -> None:
        for name in ("1 Bake", "2 bake bread", "3 bake_bread"):
            self.write_card(name, "ready")
        self.write_card("4 bake-bread", "ready")
        problems = task_tree_problems(self.atlas / "work", STATUSES)
        self.assertEqual(len(problems), 3)
        for name in ("1 Bake", "2 bake bread", "3 bake_bread"):
            self.assertTrue(any(problem.startswith(f"{name}: ") for problem in problems), name)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
