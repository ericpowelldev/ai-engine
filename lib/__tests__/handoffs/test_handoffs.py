"""Tests of reading a handed value."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from lib.handoffs.handoffs import handed_object

# TYPES ---------------------------------------------------------------- #


class Handed:
    """Anything with `get`: the values handed under each name."""

    def __init__(self, values: dict) -> None:
        self.values = values

    def get(self, name: str):
        return self.values.get(name, [])


# CORE - HANDOFFS TESTS ---------------------------------------------------------------- #


class HandedObjectTest(unittest.TestCase):
    def test_the_first_object_with_every_key_is_given(self) -> None:
        handoffs = Handed({"places": ["text", {"a": 1}, {"a": 1, "b": 2}, {"a": 1, "b": 3}]})
        self.assertEqual(handed_object(handoffs, "places", ("a", "b")), ({"a": 1, "b": 2}, None))

    def test_a_key_may_hold_any_value_when_only_present_is_asked(self) -> None:
        self.assertEqual(handed_object(Handed({"n": [{"a": None}]}), "n", ("a",)), ({"a": None}, None))

    def test_text_keys_need_a_text_with_something_in_it(self) -> None:
        handoffs = Handed({"n": [{"a": ""}, {"a": 3}, {"a": "ok"}]})
        self.assertEqual(handed_object(handoffs, "n", text_keys=("a",)), ({"a": "ok"}, None))

    def test_a_missing_name_gives_the_problem(self) -> None:
        value, problem = handed_object(Handed({}), "places", ("a",))
        self.assertIsNone(value)
        self.assertIn("places", problem)
        self.assertIn("a", problem)

    def test_a_value_that_lacks_a_key_gives_the_problem_naming_all_keys(self) -> None:
        value, problem = handed_object(Handed({"n": [{"a": "x"}]}), "n", ("a",), ("b",))
        self.assertIsNone(value)
        self.assertIn("a, b", problem)

    def test_no_keys_asked_takes_the_first_object(self) -> None:
        self.assertEqual(handed_object(Handed({"n": [1, {}]}), "n"), ({}, None))
        self.assertEqual(handed_object(Handed({"n": [1]}), "n")[1], "the handoff n is missing")

    def test_a_name_that_gives_none_is_a_problem(self) -> None:
        class NoneHandoffs:
            def get(self, name):
                return None

        self.assertIsNone(handed_object(NoneHandoffs(), "n")[0])


if __name__ == "__main__":
    unittest.main()
