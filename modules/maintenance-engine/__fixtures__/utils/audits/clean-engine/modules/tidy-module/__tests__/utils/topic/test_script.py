"""A made-up test of script.py."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from script import greeting

# CORE ---------------------------------------------------------------- #


class ScriptTest(unittest.TestCase):
    def test_greeting_is_text(self) -> None:
        self.assertIsInstance(greeting(), str)
