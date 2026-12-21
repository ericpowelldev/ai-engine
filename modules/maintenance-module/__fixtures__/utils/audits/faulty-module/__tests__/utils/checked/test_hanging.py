"""A fixture test that runs longer than the time limit of the audit's test."""

import time
import unittest


class HangingTest(unittest.TestCase):
    def test_hangs(self) -> None:
        time.sleep(20)


if __name__ == "__main__":
    unittest.main()
