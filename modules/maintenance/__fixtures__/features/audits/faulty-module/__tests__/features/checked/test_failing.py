"""A fixture test that always fails."""

import unittest


class FailingTest(unittest.TestCase):
    def test_fails(self) -> None:
        self.assertEqual("rye", "wheat")


if __name__ == "__main__":
    unittest.main()
