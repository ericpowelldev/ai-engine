"""Tests of the routed content in the hand phase, and of the skills, handed or from entries loaded on demand, and the pieces of the always-on text that modules hand, each collected and run through the content steps once."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import profile_parts, write_json, write_stock_profile
from baseline.features.amendments.amendments import PART_SEPARATOR, TextAmendments
from baseline.features.amendments.validate import ACTION_ADDS
from baseline.features.content.entry import Entry
from baseline.features.content.gather import ContentType
from baseline.features.content.steps import STAGE_AMEND, STAGE_FILL, ContentStep
from baseline.features.wiring.session_context import Handoffs
from baseline.features.wiring.wire_profile import WireProfileResult, report_late_handed, session_texts, wire_profile
from baseline.file_names import ENGINE_VERSION_FILE_NAME, PROFILE_FILE_NAME
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.location import wired_folder_of
from lib.forms.always_on_text import ALWAYS_ON_TEXT
from lib.forms.skill import SKILL, build_skill
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
FIXTURES = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "wiring"
MARKED = "<!-- amendable: Tip -->\nHeat the oven.\n<!-- /amendable -->"
ONCE = "<once>!"

# CORE - SESSION TEXTS TESTS ---------------------------------------------------------------- #


class SessionTextsWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls._temp = temp
        root = Path(os.path.abspath(temp.name))
        home = root / "home"
        home.mkdir()
        engine = root / "engine"
        shutil.copytree(FIXTURES / "wire_profile", engine / "modules", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(FIXTURES / "session_texts" / "pantry", engine / "modules" / "pantry", ignore=shutil.ignore_patterns("__pycache__"))
        write_json(engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
        stock = write_stock_profile(engine, ["../../modules/brand-writer"])
        profile = root / "profiles" / "bakery"
        modules = [{"path": f"../../engine/modules/{name}"} for name in ("kitchen", "pantry")]
        write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts(modules)})
        cls.result: WireProfileResult = wire_profile(
            str(profile), BRAND, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform="linux", environ={}
        )
        cls.pantry_key = path_key(engine / "modules" / "pantry")
        cls.kitchen_key = path_key(engine / "modules" / "kitchen")
        folder = wired_folder_of(profile, BRAND)
        cls.seen = json.loads((folder / "seen.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def test_the_wiring_has_no_issue(self) -> None:
        self.assertEqual([(issue.source, issue.message) for issue in self.result.issues], [])

    def test_a_skill_built_from_the_routed_content_in_the_hand_phase_goes_through_the_steps_once(self) -> None:
        module, _description, body, input_hint, brand_keys = self.seen["skills"]["bake-bread"]
        self.assertEqual(module, self.pantry_key)
        self.assertIn("the corner shop", body)
        self.assertIn("/close-till", body)
        self.assertNotIn("{{", body)
        self.assertEqual(body.count(ONCE), 1)
        self.assertNotIn(ONCE + "!", body)
        self.assertEqual((input_hint, brand_keys), ("the loaf", {BRAND: {"model": "small"}}))

    def test_a_skill_of_a_later_module_wins_and_the_replaced_one_is_kept_apart(self) -> None:
        module, description, _body, input_hint, brand_keys = self.seen["skills"]["close-till"]
        self.assertEqual((module, input_hint, brand_keys), (self.pantry_key, None, {}))
        self.assertEqual(description, "Close the till of the corner shop " + ONCE)
        self.assertEqual(self.seen["replaced"], [["close-till", self.kitchen_key]])

    def test_the_always_on_pieces_come_in_order_with_their_module_and_content_type_beside_the_joined_text(self) -> None:
        pieces = self.seen["always_on_pieces"]
        self.assertEqual([(module, content_type) for module, content_type, _text in pieces], [(self.pantry_key, "notes"), (self.kitchen_key, None)])
        self.assertEqual(pieces[0][2], "Pantry first. " + ONCE)
        self.assertEqual(self.seen["always_on"], "\n\n".join(text for _module, _type, text in pieces))


class OnDemandTest(unittest.TestCase):
    def texts(self, content: dict, handed: list, issues: Issues):
        """Collect the texts of a session of two modules whose content-type `guides` is loaded on demand and whose `notes` is not, with a step that marks each text."""
        types = {name: ContentType(name, "one", Path("/one"), f"content/{name}", "validate.py", on_demand=name == "guides") for name in ("guides", "notes")}
        facts = SimpleNamespace(issues=issues, modules=[SimpleNamespace(key="one"), SimpleNamespace(key="two")])
        step = ContentStep("one", "mark", lambda text, _facts, _issues: text + ONCE, STAGE_FILL)
        return session_texts({SKILL: handed, ALWAYS_ON_TEXT: []}, types, content, [step], facts, {})

    def test_only_the_entries_of_a_type_loaded_on_demand_are_skills_through_the_steps_once(self) -> None:
        issues = Issues()
        content = {
            "guides": [
                Entry("tidy", "one", {"description": "Tidy up.", "body": "Steps.", "filetypes": ["**/*.py"]}),
                Entry("plain", "two", {"body": "Only a body."}),
                Entry("hollow", "two", {"description": "No body."}),
                Entry("no.name", "two", {"body": "Body."}),
            ],
            "notes": [Entry("note", "one", {"body": "Never on demand."})],
        }
        texts = self.texts(content, [(build_skill("bake", "Bake.", "Heat."), "two")], issues)
        self.assertEqual(sorted(texts.skills), ["bake", "plain", "tidy"])
        tidy = texts.skills["tidy"]
        self.assertEqual((tidy.module, tidy.content_type, tidy.description, tidy.body, tidy.filetypes), ("one", "guides", "Tidy up." + ONCE, "Steps." + ONCE, ("**/*.py",)))
        self.assertEqual(texts.skills["bake"].body, "Heat." + ONCE)
        self.assertEqual(texts.content["guides"][0].fields["body"], "Steps." + ONCE)
        self.assertEqual([issue.source for issue in issues], ["module two guides/hollow", "module two guides/no.name"])

    def test_the_later_module_wins_by_name_between_an_entry_and_a_handed_skill_and_the_loser_is_kept(self) -> None:
        content = {"guides": [Entry("early", "one", {"body": "Entry."}), Entry("late", "two", {"body": "Entry."})]}
        handed = [(build_skill("early", "Hand.", "Handed."), "two"), (build_skill("late", "Hand.", "Handed."), "one")]
        texts = self.texts(content, handed, Issues())
        self.assertEqual({name: (skill.module, skill.body) for name, skill in texts.skills.items()}, {"early": ("two", "Handed." + ONCE), "late": ("two", "Entry." + ONCE)})
        self.assertEqual(sorted((skill.name, skill.module, skill.body) for skill in texts.replaced_skills), [("early", "one", "Entry."), ("late", "one", "Handed.")])


class AddedCharsTest(unittest.TestCase):
    """A flow with a skill and documents and a plain skill, whose bodies the steps see as content and again as handed skills, and a guide loaded on demand."""

    @classmethod
    def setUpClass(cls) -> None:
        types = {name: ContentType(name, "one", Path("/one"), f"content/{name}", "validate.py", on_demand=name == "guides") for name in ("flows", "guides", "skills")}
        content = {
            "flows": [Entry("day", "one", {"documents": {"start": MARKED}, "shared_documents": {"terms": MARKED}, "skills": {"bake": {"body": MARKED}}}, "/one/day")],
            "guides": [Entry("tidy", "one", {"description": "Tidy up.", "body": MARKED})],
            "skills": [Entry("wrap", "one", {"description": "Wrap up.", "body": MARKED})],
        }
        handed = [
            build_skill("day-bake", "Bake.", MARKED, text_name="day--bake", content_type="flows", kind="step"),
            build_skill("wrap", "Wrap up.", MARKED),
            build_skill("plain", "Never amended.", MARKED),
        ]
        cls.tips = {"day--bake": "Bake it twice.", "wrap": "Lock up.", "tidy": "Sweep.", "day--start": "Open the door.", "~shared--terms": "A loaf is bread."}
        amendments = TextAmendments(Entry(f"/two/{name}.md", "two", {"target": name, "parts": [{"part": "Tip", "action": ACTION_ADDS, "text": tip}]}) for name, tip in cls.tips.items())
        facts = SimpleNamespace(issues=Issues(), modules=[SimpleNamespace(key="one"), SimpleNamespace(key="two")])
        step = ContentStep("one", "amend", amendments.amend_text, STAGE_AMEND)
        collected = {SKILL: [(skill, "one") for skill in handed], ALWAYS_ON_TEXT: []}
        cls.texts = session_texts(collected, types, content, [step], facts, {}, amendments.added_chars)

    def added(self, name: str) -> int:
        """Give how many characters the amendment of a text adds."""
        return len(PART_SEPARATOR + self.tips[name])

    def test_a_skill_has_what_was_added_to_its_text_by_the_name_of_the_text_and_keeps_its_kind(self) -> None:
        self.assertEqual({name: (skill.added_chars, skill.kind) for name, skill in self.texts.skills.items()}, {"day-bake": (self.added("day--bake"), "step"), "wrap": (self.added("wrap"), ""), "tidy": (self.added("tidy"), ""), "plain": (0, "")})

    def test_the_texts_give_what_was_added_to_each_amended_text_read_only(self) -> None:
        self.assertEqual(dict(self.texts.added_chars), {name: self.added(name) for name in self.tips})
        with self.assertRaises(TypeError):
            self.texts.added_chars["wrap"] = 0


class LateHandedTest(unittest.TestCase):
    def test_a_form_handed_after_the_hand_phase_is_one_warning_per_module(self) -> None:
        handoffs = Handoffs()
        handoffs.hand(SKILL, {"name": "early"}, "one")
        collected = {SKILL: handoffs.get_with_modules(SKILL)}
        handoffs.hand(SKILL, {"name": "late"}, "two")
        handoffs.hand(SKILL, {"name": "later"}, "two")
        issues = Issues()
        report_late_handed(handoffs, collected, issues)
        self.assertEqual([issue.source for issue in issues], ["module two"])


if __name__ == "__main__":
    unittest.main()
