"""Tests of printing what is in effect for a profile: the chain, the modules in order with their features and settings, the entries that do not load, the flow, the agent's settings, the envs, and a project's profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.features.issues.issues import module_text
from baseline.features.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.profiles.loaded_modules import REASON_NO_MODULE, REASON_OFF, REASON_UNREADABLE
from baseline.features.entry.scripts.load_order import AGENT_SETTINGS_TITLE, FLOW_TITLE, HIDDEN_TEXT, ISSUES_TITLE, LIMITS_TITLE, NONE_TEXT, SCRIPT_NAME, main, parse_arguments
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.wired_folder.places import places_of
from baseline.file_names import PLACES_PATH
from lib.forms.settings_document import DOCUMENT_PATH
from lib.sessions.flow import DEFAULT_FLOW, FLOW_VALUE_NAME, FLOWS_CONTENT_TYPE
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME, set_value

# HELPERS ---------------------------------------------------------------- #


def write_profile(folder: str, modules: Optional[Dict[str, str]] = None, listed: Optional[List[str]] = None, configuration: Optional[Dict[str, dict]] = None) -> str:
    """Write a profile that names and lists the modules of the temporary root's modules folder after the inherited ones, unless a load order is given, and give the path of its file."""
    file = os.path.join(folder, "profile.json")
    modules = modules or {}
    write_json(file, {"name": os.path.basename(folder), "modules": modules, "load_order": listed or ["...", *modules], "configuration": configuration or {}})
    return file


def module_paths(*names: str) -> Dict[str, str]:
    """Name each module of the temporary root's modules folder, from a profile two folders deep."""
    return {name: f"../../modules/{name}" for name in names}


# CORE - LOAD ORDER SCRIPT TESTS ---------------------------------------------------------------- #


class LoadOrderScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        cls.root = os.path.abspath(cls._temp.name)
        cls.home = os.path.join(cls.root, "home")
        os.makedirs(cls.home)
        cls.engine = os.path.join(cls.root, "engine")
        write_json(os.path.join(cls.engine, ENGINE_VERSION_FILE_NAME), {"version": "1.0.0"})
        write_json(os.path.join(cls.engine, "baseline", "module.json"), {"name": "The baseline", "features": {"core": True}, "options": {"width": 1}})
        cls.stock = os.path.join(cls.engine, "profiles", "stock")
        write_json(os.path.join(cls.stock, "profile.json"), {"name": "stock", "modules": {"flour": "../../../modules/flour"}, "load_order": ["flour"], "limits": {"general": {"body": 100}, "glossary": {"meaning": 9}}})
        for name in ("flour", "baker", "shop-tools"):
            write_json(os.path.join(cls.root, "modules", name, "module.json"), {"name": f"The {name}"})
        os.makedirs(os.path.join(cls.root, "modules", "cracked"))
        Path(cls.root, "modules", "cracked", "module.json").write_text("[]", encoding="utf-8")
        os.makedirs(os.path.join(cls.root, "modules", "empty"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        cls.profile_file = write_profile(cls.profile, module_paths("baker", "empty", "cracked"), ["...", "baker", "empty", "cracked", "ghost"], {"flour": {"enabled": False}})
        cls.project = os.path.join(cls.root, "projects", "shop", ".profile")
        write_json(os.path.join(cls.project, "profile.json"), {"modules": {"shop-tools": "../../../modules/shop-tools"}, "load_order": ["...", "shop-tools"]})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def printed(self, argv: List[str], expected_code: int = 0, session: Optional[Dict[str, str]] = None) -> str:
        """Run the script's main with the temporary engine root and home, and a session's variables when given, and give what it printed."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(expected_code, main(argv, {"HOME": self.home, **(session or {})}, self.engine))
        return output.getvalue()

    def sections(self, text: str) -> Dict[str, List[str]]:
        """Give the lines of each section by its title, without their indent, no title appearing twice."""
        blocks = [block.splitlines() for block in text.strip().split("\n\n")]
        found = {block[0]: [line.strip() for line in block[1:]] for block in blocks}
        self.assertEqual(len(found), len(blocks))
        return found

    def test_the_chain_and_the_modules_in_order_with_the_file_that_places_each(self) -> None:
        sections = self.sections(self.printed(["--profile", self.profile]))
        self.assertEqual(sections["Profiles, from the engine's own to the launched one:"], [f"stock  [{self.stock}]", f"bakery  [{self.profile}]"])
        self.assertEqual(sections["Project's profile:"], [NONE_TEXT])
        modules = [title for title in sections if title[:1].isdigit()]
        self.assertEqual(len(modules), 2)
        self.assertTrue(modules[0].startswith("1. ") and "(The baseline)" in modules[0])
        self.assertEqual(modules[1], f"2. {module_text(os.path.join(self.root, 'modules', 'baker'), 'The baker')}  [{self.profile_file}]")

    def test_the_entries_that_do_not_load_with_their_reasons_and_files_and_the_issues(self) -> None:
        sections = self.sections(self.printed(["--profile", self.profile]))
        expected = [("flour", REASON_OFF, self.profile_file), ("empty", REASON_NO_MODULE, self.profile_file), ("cracked", REASON_UNREADABLE, os.path.join(self.root, "modules", "cracked", "module.json"))]
        lines = [f"{os.path.join(self.root, 'modules', name)}: {reason}  [{file}]" for name, reason, file in expected]
        self.assertEqual(sorted(sections["Entries that do not load:"]), sorted(lines))
        self.assertEqual(2, len([line for line in sections[ISSUES_TITLE] if self.profile_file in line]))

    def test_the_issues_come_first_also_when_there_is_none(self) -> None:
        self.assertEqual(list(self.sections(self.printed(["--profile", self.profile])))[0], ISSUES_TITLE)
        clean = os.path.join(self.root, "profiles", "bakery-clean")
        write_profile(clean, module_paths("baker"))
        self.assertEqual(self.printed(["--profile", clean]).splitlines()[:2], [ISSUES_TITLE, f"  {NONE_TEXT}"])

    def test_the_features_and_the_settings_in_effect_with_the_file_of_each(self) -> None:
        oven = os.path.join(self.root, "modules", "oven")
        declared = os.path.join(oven, "module.json")
        write_json(declared, {"name": "oven", "description": "Heats.", "options": {"crust": "thin", "rack": {"height": 2}}, "features": {"steam": True, "timer": True}})
        second = os.path.join(self.root, "profiles", "bakery-two")
        file = write_profile(second, module_paths("oven"), configuration={"oven": {"options": {"crust": "thick"}, "features": {"steam": False}}})
        sections = self.sections(self.printed(["--profile", second]))
        self.assertEqual(
            next(lines for title, lines in sections.items() if f"{oven} (" in title),
            ["Heats.", f"feature steam: off  [{file}]", f"feature timer: on  [{declared}]", f'crust = "thick"  [{file}]', f"rack.height = 2  [{declared}]"],
        )

    def test_the_baseline_lists_its_options_and_no_feature_switch(self) -> None:
        sections = self.sections(self.printed(["--profile", self.profile]))
        lines = next(lines for title, lines in sections.items() if "(The baseline)" in title)
        self.assertEqual(lines, [f"width = 1  [{os.path.join(self.engine, 'baseline', 'module.json')}]"])

    def test_every_limit_in_effect_shows_after_the_modules_with_the_file_that_sets_it(self) -> None:
        profile = os.path.join(self.root, "profiles", "bakery-limits")
        file = write_profile(profile, module_paths("baker"))
        write_json(file, {**json.loads(Path(file).read_text(encoding="utf-8")), "limits": {"general": {"body": 50}}})
        sections = self.sections(self.printed(["--profile", profile]))
        stock_file = os.path.join(self.stock, "profile.json")
        self.assertEqual(sections[LIMITS_TITLE], [f"general.body = 50  [{file}]", f"glossary.meaning = 9  [{stock_file}]"])
        titles = list(sections)
        self.assertTrue(titles[titles.index(LIMITS_TITLE) - 1][:1].isdigit())

    def test_the_envs_with_their_sources_and_no_secret(self) -> None:
        third = os.path.join(self.root, "profiles", "bakery-three")
        write_profile(third)
        file = os.path.join(third, ".local", "env.json")
        write_json(file, {"envs": {"OVEN": "hot"}, "secrets": {"TOKEN": "do-not-print"}})
        text = self.printed(["--profile", third])
        self.assertEqual(self.sections(text)["Envs:"], [f'OVEN = "hot"  [{file}]', f"TOKEN = {HIDDEN_TEXT}  [{file}]"])
        self.assertNotIn("do-not-print", text)

    def test_a_project_profile_is_laid_over_last_and_the_session_gives_both_when_none_is_given(self) -> None:
        text = self.printed(["--profile", self.profile, "--project-profile", self.project])
        sections = self.sections(text)
        self.assertIn(f"[{self.project}]", sections["Project's profile:"][0])
        self.assertIn(os.path.join(self.root, "modules", "shop-tools"), [title for title in sections if title[:1].isdigit()][-1])
        self.assertEqual(self.printed([], session={PROFILE_FOLDER_VARIABLE: self.profile, PROJECT_PROFILE_FOLDER_VARIABLE: self.project}), text)
        self.assertEqual(self.printed([], FAILURE_EXIT_CODE), "")

    def test_the_session_flow_wins_for_the_session_profile_and_a_given_profile_shows_each_starting_flow(self) -> None:
        swap = os.path.join(self.root, "modules", "swap")
        content_types = {FLOWS_CONTENT_TYPE: {"path": "content/flows", "validator": "validate.py"}}
        write_json(os.path.join(swap, "module.json"), {"name": "swap", "options": {"starting_flow": ""}, "content_types": content_types})
        plain = os.path.join(self.root, "modules", "plain")
        write_json(os.path.join(plain, "module.json"), {"name": "plain", "options": {"starting_flow": ""}})
        profile = os.path.join(self.root, "profiles", "spring")
        configuration = {"swap": {"options": {"starting_flow": "swap-day"}}, "plain": {"options": {"starting_flow": "plain-day"}}}
        write_profile(profile, module_paths("swap", "plain"), configuration=configuration)
        wired = os.path.join(self.root, "wired")
        places = places_of(Path(profile), Path(self.engine), {})
        write_json(os.path.join(wired, PLACES_PATH), places.to_dict())
        set_value(Path(places.sessions_folder), "session-1", FLOW_VALUE_NAME, "plant-sale")
        session = {PROFILE_FOLDER_VARIABLE: profile, WIRED_FOLDER_VARIABLE: wired, SESSION_ID_VARIABLE: "session-1"}
        own = self.sections(self.printed([], session=session))[FLOW_TITLE]
        self.assertEqual(1, len(own))
        self.assertTrue(own[0].startswith("plant-sale "))
        given = self.sections(self.printed(["--profile", profile], session=session))[FLOW_TITLE]
        self.assertEqual(1, len(given))
        self.assertTrue(given[0].startswith("swap-day "))
        self.assertIn(swap, given[0])
        write_profile(profile, module_paths("swap"), configuration={"swap": {"options": {"starting_flow": ""}}})
        blank = self.sections(self.printed(["--profile", profile], session=session))[FLOW_TITLE]
        self.assertEqual(1, len(blank))
        self.assertTrue(blank[0].startswith(f"{DEFAULT_FLOW} "))
        write_json(make_session_folder(Path(places.sessions_folder), "session-1") / VALUES_FILE_NAME, ["damaged"])
        errors = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
            self.assertEqual(main([], {"HOME": self.home, **session}, self.engine), 0)
        self.assertIn(VALUES_FILE_NAME, errors.getvalue())

    def test_the_agent_settings_of_the_session_brand_show_with_their_module_and_a_left_out_group_shows_no_line(self) -> None:
        mixer = os.path.join(self.root, "modules", "mixer")
        write_json(os.path.join(mixer, "module.json"), {"name": "mixer"})
        write_json(
            os.path.join(mixer, DOCUMENT_PATH.format(brand="brandx")),
            {
                "enforce": [{"why": "a", "settings": {"permissions": {"allow": ["Read(x)"]}, "env": {"SITE": "s"}}}, {"why": "", "settings": {"bad": 1}}],
                "ignore": [{"why": "c", "patterns": ["state"]}, {"why": "d", "patterns": ["fine", 3]}],
            },
        )
        write_json(os.path.join(mixer, DOCUMENT_PATH.format(brand="brandy")), {"ignore": [{"why": "e", "patterns": ["other"]}]})
        profile = os.path.join(self.root, "profiles", "mixing")
        write_profile(profile, module_paths("mixer"))
        lines = self.sections(self.printed(["--profile", profile], session={BRAND_VARIABLE: "brandx"}))[AGENT_SETTINGS_TITLE]
        source = module_text(mixer, "mixer")
        self.assertEqual(lines, [f'enforce env.SITE = "s"  [{source}]', f'enforce permissions.allow = ["Read(x)"]  [{source}]', f"ignore state  [{source}]"])
        self.assertEqual(self.sections(self.printed(["--profile", profile]))[AGENT_SETTINGS_TITLE], [NONE_TEXT])

    def test_a_folder_that_is_no_profile_prints_nothing_and_gives_the_failure_code(self) -> None:
        self.assertEqual("", self.printed(["--profile", self.home], FAILURE_EXIT_CODE))

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            parse_arguments(["--prof", "x"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {SCRIPT_NAME}"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
