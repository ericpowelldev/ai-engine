"""A fixture test that asserts nothing."""

import unittest


class WeakTest(unittest.TestCase):
    def test_nothing(self) -> None:
        loaves = 2
        loaves += 1


if __name__ == "__main__":
    unittest.main()
