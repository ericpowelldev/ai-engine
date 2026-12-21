"""Tests of the content steps of content-placeholders on single texts, and of wiring a temporary profile that loads this module, a fixture module with a procedure, and the agent module of a brand."""

# IMPORTS ---------------------------------------------------------------- #

import os
import shlex
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, agent_module_folder, stock_brand, write_json, write_stock_profile
from baseline.connectors.session_context import SessionEnvs
from baseline.connectors.wire_profile import wire_profile
from baseline.connectors.wiring_load import load_wiring
from baseline.content.steps import STAGE_FILL, STAGE_REMOVE_MARKERS, TextFacts
from baseline.file_names import (
    ENGINE_VERSION_FILE_NAME,
    ENVS_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    PROFILE_FILE_NAME,
)
from baseline.issues.issues import Issues
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "shared" / "pantry"
FIXTURE_NAME = "pantry"
BRAND = stock_brand()
AGENT_MODULE_FOLDER = agent_module_folder(BRAND)
PLATFORM = "linux"
ENGINE_ROOT = "engine-root"
WIRED_FOLDER = "wired-folder"
SOURCE = "a text of the test"
ENV_NAME = "PANTRY_FOLDER"
ENV_VALUE = "the cellar"
SECRET_NAME = "PANTRY_KEY"
LABEL_OPTION = "label_style"
LABEL_PLAIN = "plain"
LABEL_SWAP = "swap"

# HELPERS ---------------------------------------------------------------- #


def _steps() -> dict:
    """Load this module's wiring as a wiring does, and give its content steps by stage."""
    wirings = load_wiring([SimpleNamespace(key=MODULE_FOLDER.name, folder=str(MODULE_FOLDER))], BRAND, Issues())
    return dict(wirings[0].content_steps)


def _facts(module: str = FIXTURE_NAME, settings: Optional[dict] = None) -> TextFacts:
    """Give the facts of a text that a module brings, in a wiring that loads the fixture module, with its module's given resolved settings, one env, and one secret."""
    context = SimpleNamespace(
        envs=SessionEnvs({ENV_NAME: ENV_VALUE, SECRET_NAME: "hidden"}, frozenset({SECRET_NAME})),
        places=SimpleNamespace(engine_root=ENGINE_ROOT, module_folders={FIXTURE_NAME: str(FIXTURE_MODULE)}),
        wired_folder=WIRED_FOLDER,
    )
    return TextFacts(SOURCE, module, "notes", "a-note", context, {LABEL_OPTION: LABEL_PLAIN} if settings is None else settings)


# VARIABLES ---------------------------------------------------------------- #

STEPS = _steps()
FILL = STEPS[STAGE_FILL]
REMOVE_MARKERS = STEPS[STAGE_REMOVE_MARKERS]

# CORE - TESTS ---------------------------------------------------------------- #


class FillStageTest(unittest.TestCase):
    def setUp(self) -> None:
        self.issues = Issues()

    def fill(self, text: str, module: str = FIXTURE_NAME) -> str:
        return FILL(text, _facts(module), self.issues)

    def test_an_include_gives_its_section_with_the_envs_inside_it_filled(self) -> None:
        self.assertEqual(self.fill("{{INCLUDE:docs/shelf.md#Labels}}"), f"Each jar is labeled in {ENV_VALUE}.")
        self.assertEqual(len(self.issues), 0)

    def test_an_include_without_a_heading_gives_the_document_without_its_frontmatter(self) -> None:
        filled = self.fill("{{INCLUDE:docs/shelf.md}}")
        self.assertTrue(filled.startswith("# Shelves"))
        self.assertIn("Wipe each shelf weekly.", filled)

    def test_an_include_that_cannot_be_filled_stays_with_an_issue(self) -> None:
        for text in ("{{INCLUDE:../outside.md}}", "{{INCLUDE:docs/absent.md}}", "{{INCLUDE:docs/shelf.md#No such heading}}"):
            with self.subTest(text=text):
                issues = Issues()
                self.assertEqual(FILL(text, _facts(), issues), text)
                self.assertEqual(len(issues), 1)

    def test_a_secret_env_and_a_missing_env_stay_with_an_issue_each(self) -> None:
        text = "{{ENV:%s}} {{ENV:NOT_SET}}" % SECRET_NAME
        self.assertEqual(self.fill(text), text)
        self.assertEqual(len(self.issues), 2)

    def test_a_script_of_the_texts_own_module_becomes_the_line_that_starts_it_from_the_module_s_folder(self) -> None:
        filled = self.fill("Run {{SCRIPT:stock}}.")
        self.assertEqual(filled, f"Run {run_line(ENGINE_ROOT, WIRED_FOLDER, FIXTURE_MODULE, 'stock')}.")
        self.assertIn(str(FIXTURE_MODULE), shlex.split(filled))

    def test_a_script_the_module_does_not_declare_stays_with_an_issue(self) -> None:
        for module, text in ((FIXTURE_NAME, "{{SCRIPT:absent}}"), ("not-loaded", "{{SCRIPT:stock}}")):
            with self.subTest(module=module):
                issues = Issues()
                self.assertEqual(FILL(text, _facts(module), issues), text)
                self.assertEqual(len(issues), 1)

    def test_a_util_of_the_texts_own_module_becomes_the_absolute_path_of_its_file(self) -> None:
        self.assertEqual(self.fill("Run {{UTIL:stock/stock.py}}."), f"Run {FIXTURE_MODULE / 'utils' / 'stock' / 'stock.py'}.")
        self.assertEqual(len(self.issues), 0)

    def test_a_util_that_leaves_utils_is_missing_or_is_a_folder_stays_with_an_issue(self) -> None:
        for text in ("{{UTIL:../module.json}}", "{{UTIL:/etc/hosts}}", "{{UTIL:stock/absent.py}}", "{{UTIL:stock}}"):
            with self.subTest(text=text):
                issues = Issues()
                self.assertEqual(FILL(text, _facts(), issues), text)
                self.assertEqual(len(issues), 1)

    def test_a_util_in_a_text_of_a_module_that_is_not_loaded_stays_with_an_issue(self) -> None:
        issues = Issues()
        text = "{{UTIL:stock/stock.py}}"
        self.assertEqual(FILL(text, _facts("not-loaded"), issues), text)
        self.assertEqual(len(issues), 1)

    def test_placeholders_inside_a_code_fence_stay_literal(self) -> None:
        text = "```\n{{INCLUDE:docs/shelf.md}} {{ENV:%s}} {{SCRIPT:stock}} {{UTIL:stock/stock.py}}\n```\n" % ENV_NAME
        self.assertEqual(self.fill(text), text)
        self.assertEqual(len(self.issues), 0)


class RemoveMarkersStageTest(unittest.TestCase):
    def test_when_stretches_follow_the_modules_resolved_settings_and_amendable_markers_leave_their_text(self) -> None:
        text = (
            f"<!-- when: {LABEL_OPTION}={LABEL_PLAIN} -->\nPlain.\n<!-- /when -->\n<!-- when: {LABEL_OPTION}={LABEL_SWAP} -->\nSwap.\n<!-- /when -->\n"
            "<!-- amendable: closing -->\nClose.\n<!-- /amendable -->\n"
        )
        for value, kept in ((LABEL_PLAIN, "Plain.\n"), (LABEL_SWAP, "Swap.\n")):
            with self.subTest(value=value):
                issues = Issues()
                self.assertEqual(REMOVE_MARKERS(text, _facts(settings={LABEL_OPTION: value}), issues), kept + "Close.\n")
                self.assertEqual(len(issues), 0)

    def test_a_when_marker_on_an_option_the_module_lacks_drops_its_stretch_with_an_issue(self) -> None:
        issues = Issues()
        self.assertEqual(REMOVE_MARKERS("<!-- when: shelf=top -->\nTop.\n<!-- /when -->\nRest.", _facts(), issues), "Rest.")
        self.assertEqual(len(issues), 1)

    def test_a_broken_marker_leaves_the_text_as_written_with_an_issue(self) -> None:
        text = "<!-- amendable: closing -->\nClose."
        issues = Issues()
        self.assertEqual(REMOVE_MARKERS(text, _facts(), issues), text)
        self.assertEqual(len(issues), 1)

    def test_a_marker_inside_a_code_fence_stays_literal(self) -> None:
        text = "```\n<!-- amendable: closing -->\n```\n"
        self.assertEqual(REMOVE_MARKERS(text, _facts(), Issues()), text)


class PlaceholdersWiringTest(unittest.TestCase):
    def test_a_profile_that_loads_the_module_fills_a_procedure_by_its_settings_with_no_issue(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        home = root / "home"
        home.mkdir()
        engine = root / "engine"
        engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, engine / ENGINE_VERSION_FILE_NAME)
        stock = write_stock_profile(engine)
        profile = root / "profiles" / "bakery"
        write_json(profile / PROFILE_FILE_NAME, {"name": "bakery", "brands": [BRAND]})
        write_json(profile / ENVS_FILE_NAME, {"envs": {ENV_NAME: ENV_VALUE}})
        modules = [
            {"path": str(MODULE_FOLDER)},
            {"path": str(FIXTURE_MODULE), "options": {LABEL_OPTION: LABEL_SWAP}},
            {"path": str(AGENT_MODULE_FOLDER), "options": {"install_plugins": False}},
        ]
        write_json(profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": modules})
        result = wire_profile(str(profile), BRAND, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform=PLATFORM, environ={})
        self.assertEqual(result.issues.as_dicts(), [])
        written = "\n".join(path.read_text(encoding="utf-8") for path in result.wired_folder.rglob("*.md"))
        self.assertIn(f"Each jar is labeled in {ENV_VALUE}.", written)
        self.assertIn(f"Run {run_line(str(engine), result.wired_folder, FIXTURE_MODULE, 'stock')} in {ENV_VALUE}.", written)
        self.assertIn("Write swap labels.\nClose the pantry door.", written)
        self.assertNotIn("<!-- when", written)
        self.assertNotIn("<!-- amendable", written)


if __name__ == "__main__":
    unittest.main()
