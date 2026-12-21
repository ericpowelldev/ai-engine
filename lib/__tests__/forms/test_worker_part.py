"""Tests of the worker part form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.worker_part import build_worker_part, worker_part_problem

# CORE - WORKER PART TESTS ---------------------------------------------------------------- #


class WorkerPartTest(unittest.TestCase):
    def test_parts_with_empty_or_missing_texts_are_refused(self) -> None:
        self.assertIsNone(worker_part_problem(build_worker_part("glossary", "text")))
        for value in ({"content_type": "glossary", "text": " "}, {"text": "a"}, ["glossary", "a"]):
            with self.subTest(value=value):
                self.assertIsNotNone(worker_part_problem(value))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
