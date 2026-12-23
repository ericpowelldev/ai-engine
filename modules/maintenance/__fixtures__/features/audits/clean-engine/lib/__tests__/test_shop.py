"""A made-up test of a clean engine."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

# CORE - TESTS ---------------------------------------------------------------- #


class ShopTest(unittest.TestCase):
    def test_a_word_is_whole(self):
        self.assertEqual("shop".upper(), "SHOP")


if __name__ == "__main__":
    unittest.main()
