"""Fixture tests of the library: one that fails, and one that asserts nothing."""

import unittest


class TwinsTest(unittest.TestCase):
    def test_fails(self):
        self.assertEqual("rye".upper(), "WHEAT")

    def test_nothing(self):
        loaves = 2
        loaves += 1


if __name__ == "__main__":
    unittest.main()
