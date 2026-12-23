"""A fixture test that passes."""

import unittest


class PassingTest(unittest.TestCase):
    def test_passes(self) -> None:
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
