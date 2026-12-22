import unittest

import greeting


class GreetingTest(unittest.TestCase):
    def test_the_greeting_ends_with_the_name(self):
        self.assertTrue(greeting.greet("Ada").endswith(", Ada"))


if __name__ == "__main__":
    unittest.main()
