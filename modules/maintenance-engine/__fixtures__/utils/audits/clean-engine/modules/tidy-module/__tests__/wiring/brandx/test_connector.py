"""A made-up test of the wiring for one brand."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from connector import connector_name

# CORE ---------------------------------------------------------------- #


class ConnectorTest(unittest.TestCase):
    def test_name_is_text(self) -> None:
        self.assertIsInstance(connector_name(), str)
