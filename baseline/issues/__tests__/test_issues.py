"""Tests of the wiring issue collector."""

# IMPORTS ---------------------------------------------------------------- #

import unittest

from baseline.issues.issues import Issue, Issues

# CORE - ISSUES TESTS ---------------------------------------------------------------- #


class IssuesTest(unittest.TestCase):
    def test_collects_in_order_with_source_and_message(self) -> None:
        issues = Issues()
        issues.add("one", "first")
        issues.add("two", "second")
        self.assertEqual(list(issues), [Issue("one", "first"), Issue("two", "second")])
        self.assertEqual(len(issues), 2)

    def test_never_raises_on_odd_values(self) -> None:
        issues = Issues()
        issues.add(None, ValueError("bad"))
        issues.add(3, {"a": 1})
        self.assertEqual(len(issues), 2)
        self.assertEqual(list(issues)[0], Issue("None", "bad"))

    def test_extend_appends_another_collection(self) -> None:
        first, second = Issues(), Issues()
        first.add("a", "1")
        second.add("b", "2")
        first.extend(second)
        self.assertEqual([item.source for item in first], ["a", "b"])

    def test_iterating_a_copy_allows_adding_meanwhile(self) -> None:
        issues = Issues()
        issues.add("a", "1")
        for _ in issues:
            issues.add("b", "2")
        self.assertEqual(len(issues), 2)

    def test_as_dicts(self) -> None:
        issues = Issues()
        issues.add("a", "1")
        self.assertEqual(issues.as_dicts(), [{"source": "a", "message": "1"}])
