"""Tests of the placeholders and the markers on single texts of an item and of a module, and of a wiring that fills the texts of a fixture module's skills."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import shlex
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from baseline.__tests__.engine_test_helpers import profile_parts, write_json, write_stock_profile, write_text
from baseline.features.content.steps import TextFacts
from baseline.features.entry.scripts.run import script_path_of
from baseline.features.issues.issues import Issues
from baseline.features.placeholders.markers import remove_markers
from baseline.features.placeholders.placeholders import NO_VALUE_TEXT, fill_placeholders, write_skill_names
from baseline.features.wiring.session_context import ModuleFacts, SessionEnvs
from baseline.features.wiring.wire_profile import wire_profile
from baseline.file_names import ENGINE_ROOT as REAL_ENGINE_ROOT, ENGINE_VERSION_FILE_NAME, PROFILE_FILE_NAME
from lib.__tests__.links import make_link
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

PANTRY = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "placeholders" / "pantry"
ITEM = PANTRY / "content" / "skills" / "stock-check"
ITEM_SCRIPT = "content/skills/stock-check/scripts/count.py"
PACK_SCRIPT = "content/trips/market/skills/pack/scripts/weigh.py"
ENGINE_ROOT = "engine-root"
WIRED_FOLDER = "wired-folder"
ENV_NAME = "PANTRY_FOLDER"
ENV_VALUE = "the cellar"
SECRET_NAME = "PANTRY_KEY"
LABEL_OPTION = "label_style"

# HELPERS ---------------------------------------------------------------- #


def facts_of(folder: Optional[Path] = None, settings: Optional[dict] = None, module_folder: Path = PANTRY) -> TextFacts:
    """Give the facts of a text of the fixture module, in an item when its folder is given, with one env, one secret, and one skill."""
    context = SimpleNamespace(
        envs=SessionEnvs({ENV_NAME: ENV_VALUE, SECRET_NAME: "hidden"}, frozenset({SECRET_NAME})),
        places=SimpleNamespace(engine_root=ENGINE_ROOT),
        wired_folder=WIRED_FOLDER,
        modules=(ModuleFacts("pantry", str(module_folder), scripts={"stock": "features/shelves/scripts/stock.py"}),),
    )
    return TextFacts("a text", "pantry", "notes", "a-note", str(folder) if folder else None, {"bake": None}, context, settings or {})


# CORE - TESTS ---------------------------------------------------------------- #


class FillTest(unittest.TestCase):
    def assert_filled(self, text: str, expected: str, folder: Optional[Path] = None) -> None:
        """Fill a text with no issue."""
        issues = Issues()
        self.assertEqual(fill_placeholders(text, facts_of(folder), issues), expected)
        self.assertEqual(issues.as_dicts(), [])

    def test_an_include_gives_its_section_with_the_envs_inside_it_filled(self) -> None:
        self.assert_filled("{{INCLUDE:docs/shelf.md#Labels}}", f"Each jar is labeled in {ENV_VALUE}.")
        whole = fill_placeholders("{{INCLUDE:docs/shelf.md}}", facts_of(), Issues())
        self.assertTrue(whole.startswith("# Shelves"))
        self.assertIn("Wipe each shelf weekly.", whole)

    def test_a_file_and_an_include_are_looked_for_in_the_item_and_then_in_the_module(self) -> None:
        self.assert_filled("{{FILE:jars.md}}", (ITEM / "jars.md").as_posix(), ITEM)
        self.assert_filled("{{FILE:docs/shelf.md}}", (PANTRY / "docs" / "shelf.md").as_posix(), ITEM)
        self.assert_filled("{{FILE:module.json}}", (PANTRY / "module.json").as_posix())
        self.assert_filled("{{INCLUDE:jars.md}}", f"Count jars by {(ITEM / 'scripts' / 'count.py').as_posix()}.", ITEM)

    def test_a_path_into_the_shared_folder_means_the_one_beside_the_item(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(os.path.realpath(folder))
            skills = module / "content" / "skills"
            write_text(skills / "~shared" / "jars.md", "# Jars\n\nWash them.\n")
            for item in (skills / "bake", skills / "~shared"):
                issues = Issues()
                filled = fill_placeholders("{{FILE:~shared/jars.md}} {{INCLUDE:~shared/jars.md#Jars}}", facts_of(item, module_folder=module), issues)
                self.assertEqual((filled, issues.as_dicts()), (f"{skills.as_posix()}/~shared/jars.md Wash them.", []))
            for text, item in (("{{FILE:~shared/lids.md}}", skills / "bake"), ("{{FILE:~shared}}", skills / "bake"), ("{{FILE:~shared/jars.md}}", None)):
                issues = Issues()
                self.assertEqual(fill_placeholders(text, facts_of(item, module_folder=module), issues), text)
                self.assertEqual(len(issues), 1, text)

    def test_a_script_of_the_item_wins_over_one_that_the_module_names(self) -> None:
        self.assert_filled("{{SCRIPT:count}}", run_line(ENGINE_ROOT, WIRED_FOLDER, PANTRY, ITEM_SCRIPT), ITEM)
        self.assert_filled("{{SCRIPT:stock}}", run_line(ENGINE_ROOT, WIRED_FOLDER, PANTRY, "stock"), ITEM)

    def test_a_script_of_a_feature_that_is_off_stays_as_written(self) -> None:
        facts = facts_of()
        facts.context.modules = (ModuleFacts("pantry", str(PANTRY), features={"shelves": False}, scripts={"stock": "features/shelves/scripts/stock.py"}),)
        issues = Issues()
        self.assertEqual(fill_placeholders("{{SCRIPT:stock}}", facts, issues), "{{SCRIPT:stock}}")
        [issue] = issues.as_dicts()
        self.assertIn("shelves", issue["message"])

    def test_the_line_of_an_item_script_is_one_the_runner_accepts_also_through_a_link_to_the_module(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(os.path.realpath(folder))
            module, linked, item = root / "Module", root / "Linked", "Content/Stock-Item"
            write_json(module / "module.json", {"name": "temporary"})
            write_text(module / item / "scripts" / "stock.py", "")
            make_link(module, linked)
            for reached, item_folder in ((module, module / item), (linked, linked / item), (linked, module / item)):
                with self.subTest(module=reached.name, item=item_folder):
                    issues = Issues()
                    line = fill_placeholders("{{SCRIPT:stock}}", facts_of(item_folder, module_folder=reached), issues)
                    self.assertEqual(issues.as_dicts(), [])
                    self.assertEqual(line, run_line(ENGINE_ROOT, WIRED_FOLDER, reached, f"{item}/scripts/stock.py"))
                    self.assertTrue(script_path_of(*shlex.split(line)[-2:], str(REAL_ENGINE_ROOT)))

    def test_an_item_script_outside_the_module_and_a_file_that_a_link_leads_out_stay_with_an_issue(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(os.path.realpath(folder))
            module, outside = root / "module", root / "outside"
            write_text(outside / "scripts" / "stock.py", "")
            write_text(outside / "note.md", "Outside.\n")
            module.mkdir()
            make_link(outside / "note.md", module / "note.md")
            for text, item_folder in (("{{SCRIPT:stock}}", outside), ("{{FILE:note.md}}", None), ("{{INCLUDE:note.md}}", None)):
                with self.subTest(text=text):
                    issues = Issues()
                    self.assertEqual(fill_placeholders(text, facts_of(item_folder, module_folder=module), issues), text)
                    self.assertEqual(len(issues), 1)

    def test_a_placeholder_that_cannot_be_filled_stays_with_an_issue(self) -> None:
        texts = (
            "{{INCLUDE:../outside.md}}",
            "{{INCLUDE:docs/absent.md}}",
            "{{INCLUDE:docs/shelf.md#No such heading}}",
            "{{ENV:%s}}" % SECRET_NAME,
            "{{SCRIPT:absent}}",
            "{{SCRIPT:../stock-check/scripts/count}}",
            "{{FILE:/etc/hosts}}",
            "{{FILE:docs}}",
            "{{SKILL:absent}}",
        )
        for text in texts:
            with self.subTest(text=text):
                issues = Issues()
                self.assertEqual(fill_placeholders(text, facts_of(ITEM), issues), text)
                self.assertEqual(len(issues), 1)
        issues = Issues()
        fill_placeholders("{{SCRIPT:count}}", facts_of(), issues)
        self.assertEqual(len(issues), 1)

    def test_an_env_without_a_value_becomes_not_on_this_machine_and_one_that_no_module_lists_is_an_issue(self) -> None:
        cases = (
            ({ENV_NAME: ""}, [ENV_NAME], ENV_NAME, []),
            ({}, [ENV_NAME], ENV_NAME, ["not set"]),
            ({ENV_NAME: ENV_VALUE}, [], ENV_NAME, ["is listed in"]),
        )
        for values, listed, name, problems in cases:
            with self.subTest(values=values, listed=listed):
                facts, issues = facts_of(), Issues()
                facts.context.envs = SessionEnvs(values, frozenset(), frozenset(listed))
                filled = fill_placeholders("{{ENV:%s}}" % name, facts, issues)
                self.assertEqual(filled, values.get(name) or NO_VALUE_TEXT)
                self.assertEqual(len(issues), 1 if problems else 0)
                for problem, issue in zip(problems, issues):
                    self.assertIn(problem, issue.message)

    def test_the_name_of_a_skill_is_left_for_the_brand_which_writes_only_a_known_one_outside_a_fence(self) -> None:
        text = "{{SKILL:bake}} {{SKILL:absent}}\n```\n{{SKILL:bake}}\n```\n"
        self.assert_filled("{{SKILL:bake}}", "{{SKILL:bake}}")
        self.assertEqual(write_skill_names(text, facts_of(), lambda name: f"<{name}>"), text.replace("{{SKILL:bake}}", "<bake>", 1))

    def test_placeholders_inside_a_code_fence_stay_literal(self) -> None:
        text = "```\n{{INCLUDE:docs/shelf.md}} {{ENV:%s}} {{SCRIPT:stock}} {{FILE:module.json}} {{SKILL:absent}}\n```\n" % ENV_NAME
        self.assert_filled(text, text)


class MarkersTest(unittest.TestCase):
    def test_when_stretches_follow_the_modules_resolved_settings_and_amendable_markers_leave_their_text(self) -> None:
        text = (
            f"<!-- when: {LABEL_OPTION}=plain -->\nPlain.\n<!-- /when -->\n<!-- when: {LABEL_OPTION}=swap -->\nSwap.\n<!-- /when -->\n"
            "<!-- amendable: closing -->\nClose.\n<!-- /amendable -->\n"
        )
        for value, kept in (("plain", "Plain.\n"), ("swap", "Swap.\n")):
            with self.subTest(value=value):
                issues = Issues()
                self.assertEqual(remove_markers(text, facts_of(settings={LABEL_OPTION: value}), issues), kept + "Close.\n")
                self.assertEqual(len(issues), 0)

    def test_a_when_marker_on_an_option_the_module_lacks_drops_its_stretch_with_an_issue(self) -> None:
        issues = Issues()
        self.assertEqual(remove_markers("<!-- when: shelf=top -->\nTop.\n<!-- /when -->\nRest.", facts_of(), issues), "Rest.")
        self.assertEqual(len(issues), 1)

    def test_a_broken_marker_leaves_the_text_as_written_with_an_issue(self) -> None:
        text = "<!-- amendable: closing -->\nClose."
        issues = Issues()
        self.assertEqual(remove_markers(text, facts_of(), issues), text)
        self.assertEqual(len(issues), 1)

    def test_a_marker_inside_a_code_fence_stays_literal(self) -> None:
        text = "```\n<!-- amendable: closing -->\n```\n"
        self.assertEqual(remove_markers(text, facts_of(), Issues()), text)


class PlaceholdersWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        root = Path(os.path.realpath(cls._temp.name))
        cls.engine = root / "engine"
        write_json(cls.engine / ENGINE_VERSION_FILE_NAME, {"version": "1.0.0"})
        stock = write_stock_profile(cls.engine)
        profile = root / "profiles" / "bakery"
        write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", **profile_parts([{"path": str(PANTRY), "options": {LABEL_OPTION: "swap"}}])})
        write_json(profile / ".local" / "env.json", {"envs": {ENV_NAME: ENV_VALUE}})
        cls.result = wire_profile(str(profile), "brandx", engine_root=str(cls.engine), stock_profile_folder=str(stock), home_folder=str(root), platform="linux", environ={})
        cls.seen = json.loads((cls.result.wired_folder / "seen.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def line(self, script: str) -> str:
        """Give the line that starts a script of the fixture module."""
        return run_line(str(self.engine), self.result.wired_folder, PANTRY, script)

    def test_a_handed_skill_is_filled_from_its_item_and_its_module_with_no_issue(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        body = self.seen["skills"]["stock-check"]
        self.assertIn(f"Each jar is labeled in {ENV_VALUE}.", body)
        self.assertIn(f"Run {self.line(ITEM_SCRIPT)} in {ENV_VALUE}, then {self.line('stock')}", body)
        self.assertIn("Write swap labels.\nClose the pantry door.", body)
        self.assertNotIn("<!--", body)

    def test_the_documents_of_an_item_and_a_skill_inside_an_item_find_their_own_files(self) -> None:
        self.assertEqual(self.seen["content"]["stock-check"]["documents"]["jars"], f"Count jars by {(ITEM / 'scripts' / 'count.py').as_posix()}.\n")
        pack = f"Run {self.line(PACK_SCRIPT)} by {(PANTRY / 'content/trips/market/skills/pack/bags.md').as_posix()}."
        self.assertEqual(self.seen["skills"]["market--pack"], pack)
        inner = self.seen["content"]["market"]["skills"]["pack"]
        self.assertEqual((inner["body"], inner["documents"]["bags"]), (pack, f"Two bags, weighed by {self.line(PACK_SCRIPT)}.\n"))


if __name__ == "__main__":
    unittest.main()
