"""A fixture test that fails."""

import unittest


class FailingTest(unittest.TestCase):
    def test_fails(self) -> None:
        self.fail("this fixture fails")


if __name__ == "__main__":
    unittest.main()
