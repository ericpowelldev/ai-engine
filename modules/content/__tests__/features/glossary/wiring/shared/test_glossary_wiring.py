"""Tests of wiring a temporary profile that loads the glossary, a fixture module with a glossary and an always-on activity, a reader of the handed forms, the workers, and the agent module of a brand, on a temporary engine root and a temporary home, and of the terms that go to each agent role."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, instruction_file_name, stock_brand, wire_temporary_profile, wiring_file, write_json
from baseline.features.wiring.session_context import Handoffs, ModuleHandoffs
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.content.entry import Entry
from baseline.features.issues.issues import Issues
from baseline.file_names import ENV_FILE_NAME, ENVS_KEY, LOCAL_FOLDER_NAME, SECRETS_KEY

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "glossary" / "wiring" / "shared" / "seed-library"
READER_MODULE = MODULE_FOLDER / "__fixtures__" / "features" / "activities" / "wiring" / "shared" / "form-reader"
WORKERS_MODULE = MODULE_FOLDER.parent / "workers"
BRAND = stock_brand()
INSTRUCTION_FILE = instruction_file_name(BRAND)

# VARIABLES ---------------------------------------------------------------- #

GLOSSARY_TEXT = wiring_file(MODULE_FOLDER, "glossary", "shared", "glossary_text")

# CORE - TESTS ---------------------------------------------------------------- #


class GlossaryWiringTest(unittest.TestCase):
    def wire(self, envs: Optional[dict] = None) -> WireProfileResult:
        """Wire the profile, with the given env file, with this module, the fixture module, the workers, and the agent module installing no plugin."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        write_json(root / "profiles" / "seeds" / LOCAL_FOLDER_NAME / ENV_FILE_NAME, envs or {})
        modules = [LoadedModule(folder) for folder in (MODULE_FOLDER, FIXTURE_MODULE, READER_MODULE, WORKERS_MODULE, agent_module_folder(BRAND))]
        return wire_temporary_profile(root, BRAND, modules, profile_name="seeds").result

    def test_the_terms_for_the_main_agent_reach_the_report_part_glossary_and_not_the_always_on_text(self) -> None:
        result = self.wire({ENVS_KEY: {"SEED_ROOM": "cellar"}, SECRETS_KEY: {"SEED_KEY": "hidden-value"}})
        handed = json.loads((result.wired_folder / "form-reader" / "handed.json").read_text(encoding="utf-8"))
        [glossary] = [part for part in handed["orientation_report_part"] if part["name"] == GLOSSARY_TEXT.GLOSSARY_PART_NAME]
        self.assertIn("- packet (also: packets): One paper envelope of seeds of a single variety and harvest year.", glossary["text"])
        self.assertIn("- swap day: The day each spring when members trade packets.", glossary["text"])
        self.assertNotIn("donor card", glossary["text"])
        filled_term = "- seed room: The room cellar, locked with {{ENV:SEED_KEY}}."
        self.assertIn(filled_term, glossary["text"])
        definitions = [path.read_text(encoding="utf-8") for path in (result.wired_folder / "agents").glob("*.md")]
        self.assertTrue(definitions)
        for definition in definitions:
            self.assertIn(filled_term, definition)
            self.assertIn("Store every jar in the cellar, never beside {{ENV:SEED_KEY}}.", definition)
        instruction = result.wired_folder / INSTRUCTION_FILE
        self.assertNotIn("packet", instruction.read_text(encoding="utf-8") if instruction.exists() else "")


class TotalLimitTest(unittest.TestCase):
    def term(self, name: str, *roles: str) -> Entry:
        """Give a term for the named roles, or for every role."""
        return Entry(name, "seeds", {"also": [], "meaning": f"The meaning of {name}.", "wiring": {"agent_roles": list(roles)} if roles else {}})

    def issues(self, entries: list, total: int) -> list:
        """Hand the glossary of the entries under a limit on the whole, and give the messages of the issues."""
        issues = Issues()
        context = SimpleNamespace(
            texts=SimpleNamespace(content={"glossary": entries}),
            handoffs=ModuleHandoffs(Handoffs(), "content"),
            limits={"glossary": {"total": total}, "general": {"cut_percent": 10}},
            issues=issues,
            module_key="content",
        )
        GLOSSARY_TEXT.hand_glossary(context)
        return [issue["message"] for issue in issues.as_dicts()]

    def size(self, *entries: Entry) -> int:
        """Give the size of the text of the terms."""
        return len(GLOSSARY_TEXT.term_lines(entries))

    def test_a_whole_within_or_at_the_limit_or_under_no_limit_gives_no_issue(self) -> None:
        entries = [self.term("bed"), self.term("plot")]
        size = self.size(*entries)
        for total in (size + 1, size, 0):
            self.assertEqual(self.issues(entries, total), [])

    def test_the_same_text_over_the_limit_gives_one_issue_that_names_both(self) -> None:
        entries = [self.term("bed"), self.term("plot")]
        size = self.size(*entries)
        [message] = self.issues(entries, size - 1)
        self.assertTrue(message.startswith(f"the glossary for {GLOSSARY_TEXT.MAIN_ROLE_TEXT} and for {GLOSSARY_TEXT.WORKERS_ROLE_TEXT} has {size} characters"))
        self.assertIn(f"of {size - 1}: ", message)
        self.assertIn("cut to at most", message)

    def test_different_texts_are_each_judged_alone(self) -> None:
        main, workers = self.term("bed", "main"), self.term("wheelbarrow", "workers")
        small, large = self.size(main), self.size(workers)
        [message] = self.issues([main, workers], small)
        self.assertTrue(message.startswith(f"the glossary for {GLOSSARY_TEXT.WORKERS_ROLE_TEXT} has {large} characters"))
        messages = self.issues([main, workers], small - 1)
        self.assertEqual(len(messages), 2)
        self.assertTrue(messages[0].startswith(f"the glossary for {GLOSSARY_TEXT.MAIN_ROLE_TEXT} has {small} characters"))


class TermsForRoleTest(unittest.TestCase):
    def test_a_term_goes_to_the_roles_it_names_and_a_term_with_no_roles_to_every_role(self) -> None:
        entries = [
            Entry("weeding", "seeds", {"also": [], "meaning": "Pulling weeds.", "wiring": {"agent_roles": ["workers"]}}),
            Entry("bed", "seeds", {"also": [], "meaning": "A raised bed.", "wiring": {}}),
            Entry("plan", "seeds", {"also": [], "meaning": "The season's plan.", "wiring": {"agent_roles": ["main"]}}),
        ]
        self.assertEqual([entry.name for entry in GLOSSARY_TEXT.terms_for_role(entries, "workers")], ["bed", "weeding"])
        self.assertEqual([entry.name for entry in GLOSSARY_TEXT.terms_for_role(entries, "main")], ["bed", "plan"])


if __name__ == "__main__":
    unittest.main()
