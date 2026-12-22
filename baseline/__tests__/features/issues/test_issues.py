"""Tests of the wiring issue collector."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from types import SimpleNamespace

from baseline.features.issues.issues import Issue, Issues, module_text

# CORE - ISSUES TESTS ---------------------------------------------------------------- #


class IssuesTest(unittest.TestCase):
    def test_collects_in_order_with_source_and_message(self) -> None:
        issues = Issues()
        issues.add("one", "first")
        issues.add("two", "second")
        self.assertEqual(list(issues), [Issue("one", "first"), Issue("two", "second")])
        self.assertEqual(len(issues), 2)

    def test_an_issue_recorded_twice_is_kept_once(self) -> None:
        issues, other = Issues(), Issues()
        issues.add("one", "first")
        other.add("one", "first")
        issues.add("one", "first")
        issues.extend(other)
        self.assertEqual(len(issues), 1)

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

    def test_a_module_text_is_its_folder_with_its_label_in_brackets_or_the_folder_alone(self) -> None:
        self.assertEqual(module_text("/a/till", "Till"), "/a/till (Till)")
        self.assertEqual(module_text("/a/till", None), "/a/till")

    def test_named_modules_give_their_text_as_the_source_and_an_unnamed_key_stays(self) -> None:
        issues = Issues()
        issues.name_modules([SimpleNamespace(key="till-1", folder="/a/till", label="Till")])
        self.assertEqual(issues.module_source("till-1"), f"module {module_text('/a/till', 'Till')}")
        self.assertEqual(issues.module_source("baseline"), "module baseline")

    def test_as_dicts(self) -> None:
        issues = Issues()
        issues.add("a", "1")
        self.assertEqual(issues.as_dicts(), [{"source": "a", "message": "1"}])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
