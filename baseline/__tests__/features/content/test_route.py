"""Tests of the routing fields of an entry: their check and the routing they give."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from baseline.features.content.entry import Entry, for_role
from baseline.features.content.gather import ContentType
from baseline.features.content.route import MAIN_ROLE, WORKERS_ROLE, is_routed, routed_entries, routing_problem

# CONSTANTS ---------------------------------------------------------------- #

KNOWN_BRANDS = ("brandx", "brandy")

# CORE - ROUTE TESTS ---------------------------------------------------------------- #


class RoutingProblemTest(unittest.TestCase):
    def test_absent_and_valid_routing_fields_have_no_problem(self) -> None:
        self.assertIsNone(routing_problem({}, KNOWN_BRANDS))
        fields = {
            "wiring": {"agent_brands": ["brandx"], "agent_roles": ["main"], "platforms": ["linux"], "brandy": {"any": 1}},
            "filetypes": ["**/*.py"],
        }
        self.assertIsNone(routing_problem(fields, KNOWN_BRANDS))

    def test_each_wrong_form_or_unknown_item_is_a_problem(self) -> None:
        wrong = [
            {"wiring": []},
            {"wiring": {"platforms": "linux"}},
            {"wiring": {"platforms": ["amiga"]}},
            {"wiring": {"agent_brands": ["brandz"]}},
            {"wiring": {"agent_roles": ["boss"]}},
            {"wiring": {"brandx": ["not a group"]}},
            {"filetypes": "*.py"},
            {"filetypes": [""]},
            {"filetypes": ["*.{py,md}"]},
        ]
        for fields in wrong:
            with self.subTest(fields=fields):
                self.assertIsNotNone(routing_problem(fields, KNOWN_BRANDS))


class RoutedTest(unittest.TestCase):
    def test_an_entry_goes_where_its_lists_allow(self) -> None:
        open_entry = Entry("open", "one", {})
        narrow = Entry("narrow", "one", {"wiring": {"agent_brands": ["brandy"], "platforms": ["mac"]}})
        self.assertTrue(is_routed(open_entry, "brandx", "linux"))
        self.assertTrue(is_routed(narrow, "brandy", "mac"))
        self.assertFalse(is_routed(narrow, "brandx", "mac"))
        self.assertFalse(is_routed(narrow, "brandy", "linux"))

    def test_routed_entries_keep_the_load_order_per_type(self) -> None:
        content_type = ContentType("stones", "one", Path("."), "content/stones", "v.py")
        for entry in (Entry("b", "one", {}), Entry("x", "one", {"wiring": {"platforms": ["windows"]}}), Entry("a", "two", {})):
            content_type.entries[entry.name] = entry
        routed = routed_entries({"stones": content_type}, "brandx", "linux")
        self.assertEqual([entry.name for entry in routed["stones"]], ["b", "a"])


class ForRoleTest(unittest.TestCase):
    def test_an_entry_with_no_roles_goes_to_every_role_and_one_with_roles_to_those_only(self) -> None:
        everyone = Entry("all", "one", {})
        main_only = Entry("main-only", "one", {"wiring": {"agent_roles": [MAIN_ROLE]}})
        workers_only = Entry("workers-only", "one", {"wiring": {"agent_roles": [WORKERS_ROLE]}})
        entries = [everyone, main_only, workers_only]
        self.assertEqual([entry.name for entry in for_role(entries, MAIN_ROLE)], ["all", "main-only"])
        self.assertEqual([entry.name for entry in for_role(entries, WORKERS_ROLE)], ["all", "workers-only"])


if __name__ == "__main__":
    unittest.main()
