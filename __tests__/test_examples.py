"""Test of the examples: on a temporary engine root and a temporary home, each example profile wires for each brand of the engine with no issue, the example modules' procedure with its setting, always-on text, and handed part reach the wired folder, each content-type that the examples show (flows, activities, guides, checks, amendments) and each agent settings document reaches it too, and the project's profile laid over `seed-swap` brings its module's content and its setting. Also that the example atlas is an atlas to the atlas module's script, that its generated task list is what the script renders from its tasks, and that its profile laid over the engine's stock profile wires with no issue and brings the atlas module's content and its own module's content, which `seed-swap` alone does not bring. Also that every example module states the engine's version, that no example profile lists a brand, and that the example script's test passes."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import io
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List
from unittest import mock

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, link_engine_parts
from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    ENVS_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    PROJECT_MODULE_FOLDER_NAME,
    PROJECT_PROFILE_FOLDER_NAME,
    STOCK_PROFILE_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
)
from baseline.launching.machine import machine_platform
from baseline.modules.engine_version import read_engine_version
from baseline.scripts.script_session import ScriptProfile
from lib.audits.inventory import TESTS_FOLDER
from lib.audits.neutral_parts import SHARED_WIRING_FOLDER, WIRING_FOLDER, brands_of
from lib.files.python_file import load_python_file
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

# CONSTANTS ---------------------------------------------------------------- #

ATLAS_MODULE = "project-atlas"
ATLAS_SCRIPT_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / ATLAS_MODULE / "utils" / "atlas"
EXAMPLES_FOLDER = ENGINE_SOURCE_ROOT / "examples"
LINKED_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILES_FOLDER_NAME, TEMPLATES_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME)

PROCESS_FOLDER = "process-folder"
PROJECT_FOLDER = "project"
ATLAS_FOLDER = "atlas"
BASE_PROFILE = "seed-swap"
EXTENDING_PROFILE = "spring-swap"
LIBRARY_MODULE = "seed-library"
ORGANIZER_MODULE = "swap-organizer"
LABEL_OPTION = "label_style"
ENV_NAME = "SEED_LIBRARY_SITE"
PROCEDURE_FILE = Path("procedures") / "seed-intake.md"
CONTENT_FOLDER = Path("content")
INSTRUCTIONS_FILE = CONTENT_FOLDER / "instructions" / "seed-library.md"
CONNECTORS_FILE = Path(WIRING_FOLDER) / SHARED_WIRING_FOLDER / "connectors.py"
SCRIPT_TEST_FILE = Path(TESTS_FOLDER) / "utils" / "catalogue" / "test_list.py"
ATLAS_PROCEDURE_FILE = Path("procedures") / "atlas-log.md"
ATLAS_INSTRUCTIONS_FILE = CONTENT_FOLDER / "instructions" / "spring-swap-atlas.md"
PROJECT_GLOSSARY_FILE = CONTENT_FOLDER / "glossary" / "spring-swap-plan.json"
GLOSSARY_FILE = CONTENT_FOLDER / "glossary" / "seed-library.json"
ACTIVITY_FILE = CONTENT_FOLDER / "activities" / "cataloguing.json"
GUIDE_FILE = CONTENT_FOLDER / "guides" / "seed-label-print.md"
CHECK_FOLDER = CONTENT_FOLDER / "checks" / "label-year"
FLOW_FOLDER = CONTENT_FOLDER / "flows" / "swap-day"
AMENDMENT_FILE = CONTENT_FOLDER / "amendments" / "seed-label-print.md"
SETTINGS_FILE_NAME = "settings.json"
VARIETIES_FOLDER = CONTENT_FOLDER / "varieties"
TABLES_SCRIPT = "tables"
TABLES_FILE_NAME = "tables.json"
REMOVED_MODULE = "engine-study"
REMOVED_PROCEDURE_FILE = Path("procedures") / "study.md"
SECRET_ENV_NAME = "SEED_LIBRARY_TOKEN"
CHECK_DECLARATIONS_FOLDER = "checks"

WHEN_STRETCH = re.compile(r"<!-- when: (\w+)=(\w+) -->\n(.*?)\n<!-- /when -->", re.DOTALL)

# HELPERS ---------------------------------------------------------------- #


def read_json(path: Path) -> object:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def files_under(folder: Path) -> Dict[Path, str]:
    """Read every file under a folder as text, by its path relative to the folder, leaving out what is not text."""
    files = {}
    for path in folder.rglob("*"):
        if path.is_file():
            try:
                files[path.relative_to(folder)] = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
    return files


def body_of(document: str) -> str:
    """Give a markdown document's text after its frontmatter, or the whole text when it has none."""
    return document.split("\n---\n", 1)[1] if document.startswith("---\n") else document


def frontmatter_value(document: str, key: str) -> str:
    """Give the plain value of one top-level key of a markdown document's frontmatter."""
    return re.search(rf"^{key}: (.*)$", document, re.MULTILINE).group(1).strip()


def strings_in(value: object) -> List[str]:
    """Give every text inside a JSON value, however deep."""
    if isinstance(value, str):
        return [value]
    children = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
    return [text for child in children for text in strings_in(child)]


def when_stretches(text: str) -> Dict[str, str]:
    """Give the text of each `when` stretch of the label option, by the option's value."""
    return {value: body for option, value, body in WHEN_STRETCH.findall(text) if option == LABEL_OPTION}


def amendment_texts(path: Path) -> List[str]:
    """Give the text of each section of an amendment file."""
    sections = re.split(r"^## .*$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
    return [section.strip() for section in sections if section.strip()]


def plain_stretch(paragraph: str) -> str:
    """Give the longest stretch of a paragraph with no backticked pointer, which the wiring leaves as written."""
    return max(paragraph.split("`"), key=len)


def first_paragraph_of_body(text: str) -> str:
    """Give the first paragraph of a markdown text that is no heading, after its frontmatter if it has one."""
    paragraphs = [part.strip() for part in body_of(text).split("\n\n") if part.strip()]
    return next(part for part in paragraphs if not part.startswith("#"))


# DYNAMIC IMPORTS ---------------------------------------------------------------- #

if str(ATLAS_SCRIPT_FOLDER) not in sys.path:
    sys.path.insert(0, str(ATLAS_SCRIPT_FOLDER))

import atlas  # noqa: E402
import atlas_settings  # noqa: E402
import atlas_tasks  # noqa: E402

# CORE - EXAMPLE TESTS ---------------------------------------------------------------- #


class ExamplesTest(unittest.TestCase):
    """The examples are copied and wired once for each brand, and each test checks one part of what that left."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.base = Path(os.path.realpath(temporary.name))
        cls.make_machine()
        cls.engine = link_engine_parts(cls.base / "engine", LINKED_PARTS)
        cls.examples = cls.base / "examples"
        shutil.copytree(EXAMPLES_FOLDER, cls.examples, ignore=shutil.ignore_patterns("__pycache__"))
        cls.folder = cls.examples / PROCESS_FOLDER
        cls.library = cls.folder / MODULES_FOLDER_NAME / LIBRARY_MODULE
        cls.project_profile = cls.examples / PROJECT_FOLDER / PROJECT_PROFILE_FOLDER_NAME
        cls.stock_profile = cls.engine / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME
        cls.atlas_folder = cls.examples / ATLAS_FOLDER
        cls.atlas_profile = cls.atlas_folder / PROJECT_PROFILE_FOLDER_NAME
        cls.brands = brands_of((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME).iterdir())
        cls.wirings = {brand: cls.wire_examples(brand) for brand in cls.brands}

    @classmethod
    def make_machine(cls) -> None:
        """Make the temporary home and an empty folder of programs, and set them as the home and the whole path."""
        cls.home = cls.base / "home"
        programs = cls.base / "programs"
        for folder in (cls.home, programs):
            folder.mkdir()
        patcher = mock.patch.dict(os.environ, {"HOME": str(cls.home), "USERPROFILE": str(cls.home), "PATH": str(programs)})
        patcher.start()
        cls.addClassCleanup(patcher.stop)

    @classmethod
    def wire(cls, brand: str, profile: Path | str, project_profile: Path = None):
        """Wire a profile for a brand, with the project's profile laid over it when given. A profile is an example profile's name, or the folder of another profile."""
        return wire_profile(
            str(cls.folder / PROFILES_FOLDER_NAME / profile),
            brand,
            engine_root=str(cls.engine),
            stock_profile_folder=str(cls.engine / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME),
            home_folder=str(cls.home),
            platform=machine_platform(platform.system()),
            environ={},
            project_profile_folder=str(project_profile) if project_profile is not None else None,
        )

    @classmethod
    def wire_examples(cls, brand: str) -> dict:
        """Wire both example profiles, the project's profile laid over the base profile, and the atlas's profile laid over the stock profile, and give each result with the texts of its wired folder."""
        results = {
            BASE_PROFILE: cls.wire(brand, BASE_PROFILE),
            EXTENDING_PROFILE: cls.wire(brand, EXTENDING_PROFILE),
            PROJECT_FOLDER: cls.wire(brand, BASE_PROFILE, cls.project_profile),
            ATLAS_FOLDER: cls.wire(brand, cls.stock_profile, cls.atlas_profile),
        }
        return {label: (result, files_under(result.wired_folder)) for label, result in results.items()}

    def wired_texts(self, brand: str, label: str) -> List[str]:
        """Give the texts of the wired folder of one wiring."""
        return list(self.wirings[brand][label][1].values())

    def wired_files(self, brand: str, label: str) -> Dict[Path, str]:
        """Give the files of the wired folder of one wiring, by their paths in it."""
        return self.wirings[brand][label][1]

    def wired_files_ending(self, brand: str, label: str, tail: Path) -> List[str]:
        """Give the texts of the wired files whose path ends with the tail."""
        return [text for path, text in self.wired_files(brand, label).items() if path.parts[-len(tail.parts):] == tail.parts]

    def example_module(self, module: str) -> Path:
        """Give the folder of an example module."""
        return self.folder / MODULES_FOLDER_NAME / module

    def label_setting(self, profile_folder: Path) -> str:
        """Give the label option that a profile folder's load order sets for the library module."""
        return next(entry["options"][LABEL_OPTION] for entry in read_json(profile_folder / LOAD_ORDER_FILE_NAME)["modules"] if entry["path"].rstrip("/").rsplit("/", 1)[-1] == LIBRARY_MODULE)

    def atlas_under_stock(self) -> atlas.Atlas:
        """Read the example atlas the way the atlas script does, with its profile laid over the stock profile."""
        places = ScriptProfile(str(self.engine), str(self.home), str(self.stock_profile), str(self.engine / MODULES_FOLDER_NAME / ATLAS_MODULE))
        return atlas.Atlas(self.atlas_folder, atlas_settings.read_settings(places, self.atlas_folder), places)

    # Tests //

    def test_the_engine_has_a_brand_to_wire_for(self) -> None:
        self.assertTrue(self.brands)

    def test_each_example_profile_wires_with_no_issue(self) -> None:
        for brand in self.brands:
            for label, (result, _texts) in self.wirings[brand].items():
                with self.subTest(brand=brand, wiring=label):
                    self.assertEqual(result.issues.as_dicts(), [])

    def test_the_procedure_reaches_the_wired_folder_with_its_script_filled_and_only_the_label_stretch_of_the_setting(self) -> None:
        procedure = (self.library / PROCEDURE_FILE).read_text(encoding="utf-8")
        paragraph = first_paragraph_of_body(procedure)
        stretches = when_stretches(procedure)
        setting = self.label_setting(self.folder / PROFILES_FOLDER_NAME / BASE_PROFILE)
        for brand in self.brands:
            with self.subTest(brand=brand):
                procedures = [text for text in self.wired_texts(brand, BASE_PROFILE) if paragraph in text]
                self.assertTrue(procedures)
                self.assertFalse(any("{{SCRIPT:" in text for text in procedures))
                joined = "\n".join(procedures)
                self.assertEqual({value for value, body in stretches.items() if body in joined}, {setting})

    def test_the_always_on_text_reaches_the_wired_folder_with_the_env_filled(self) -> None:
        paragraph = first_paragraph_of_body((self.library / INSTRUCTIONS_FILE).read_text(encoding="utf-8"))
        site = read_json(self.folder / PROFILES_FOLDER_NAME / BASE_PROFILE / ENVS_FILE_NAME)["envs"][ENV_NAME]
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertTrue(any(paragraph in text and site in text for text in self.wired_texts(brand, BASE_PROFILE)))

    def test_the_handed_part_reaches_only_the_profile_that_loads_its_module(self) -> None:
        part_text = load_python_file(self.folder / MODULES_FOLDER_NAME / ORGANIZER_MODULE / CONNECTORS_FILE, "example_swap_organizer_connectors").PART_TEXT
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertTrue(any(part_text in text for text in self.wired_texts(brand, EXTENDING_PROFILE)))
                self.assertFalse(any(part_text in text for text in self.wired_texts(brand, BASE_PROFILE)))

    def test_the_project_profile_brings_its_module_content_and_its_setting(self) -> None:
        meaning = read_json(self.examples / PROJECT_FOLDER / PROJECT_MODULE_FOLDER_NAME / PROJECT_GLOSSARY_FILE)["terms"][0]["meaning"]
        stretch = when_stretches((self.library / PROCEDURE_FILE).read_text(encoding="utf-8"))[self.label_setting(self.project_profile)]
        for brand in self.brands:
            with self.subTest(brand=brand):
                joined = "\n".join(self.wired_texts(brand, PROJECT_FOLDER))
                self.assertIn(meaning, joined)
                self.assertIn(stretch, joined)
                self.assertNotIn(meaning, "\n".join(self.wired_texts(brand, BASE_PROFILE)))

    def test_the_glossary_reaches_the_wired_folder(self) -> None:
        term = read_json(self.library / GLOSSARY_FILE)["terms"][0]["meaning"]
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertTrue(any(term in text for text in self.wired_texts(brand, BASE_PROFILE)))

    def test_the_activity_reaches_the_wired_folder_with_its_trigger_and_its_entries(self) -> None:
        activity = read_json(self.library / ACTIVITY_FILE)
        statements = [rule["statement"] for rule in activity["rules"]] + [gotcha["do"] for gotcha in activity["gotchas"]]
        for brand in self.brands:
            with self.subTest(brand=brand):
                joined = "\n".join(self.wired_texts(brand, BASE_PROFILE))
                self.assertIn(activity["load_when"], joined)
                for statement in statements:
                    self.assertIn(statement, joined)

    def test_the_guide_reaches_the_wired_folder_as_a_procedure_without_the_amendment_in_the_base_profile(self) -> None:
        guide = (self.library / GUIDE_FILE).read_text(encoding="utf-8")
        paragraph = first_paragraph_of_body(guide)
        added = amendment_texts(self.example_module(ORGANIZER_MODULE) / AMENDMENT_FILE)
        for brand in self.brands:
            with self.subTest(brand=brand):
                guides = [text for text in self.wired_texts(brand, BASE_PROFILE) if paragraph in text]
                self.assertTrue(guides)
                self.assertIn(frontmatter_value(guide, "description"), "\n".join(guides))
                for text in added:
                    self.assertFalse(any(text in guide_text for guide_text in guides))

    def test_the_amendment_reaches_the_guide_only_in_the_profile_that_loads_its_module(self) -> None:
        paragraph = first_paragraph_of_body((self.library / GUIDE_FILE).read_text(encoding="utf-8"))
        added = amendment_texts(self.example_module(ORGANIZER_MODULE) / AMENDMENT_FILE)
        self.assertTrue(added)
        for brand in self.brands:
            with self.subTest(brand=brand):
                guides = [text for text in self.wired_texts(brand, EXTENDING_PROFILE) if paragraph in text]
                self.assertTrue(guides)
                for text in added:
                    self.assertTrue(any(text in guide_text for guide_text in guides))

    def test_the_check_reaches_the_wired_folder_as_a_declaration_of_its_script(self) -> None:
        declaration = read_json(self.library / CHECK_FOLDER / "check.json")
        for brand in self.brands:
            with self.subTest(brand=brand):
                written = self.wired_files_ending(brand, BASE_PROFILE, Path(CHECK_DECLARATIONS_FOLDER) / f"{declaration['name']}.json")
                self.assertEqual(len(written), 1)
                self.assertIn(declaration["when"], written[0])
                self.assertIn(declaration["script"], written[0])

    def test_the_flow_reaches_the_wired_folder_as_a_procedure_with_its_guide_and_its_documents(self) -> None:
        flow = self.example_module(ORGANIZER_MODULE) / FLOW_FOLDER
        readme = (flow / "README.md").read_text(encoding="utf-8")
        guide = (flow / "prepare-tables.md").read_text(encoding="utf-8")
        for brand in self.brands:
            with self.subTest(brand=brand):
                texts = self.wired_texts(brand, EXTENDING_PROFILE)
                self.assertTrue(any(frontmatter_value(readme, "description") in text and plain_stretch(first_paragraph_of_body(readme)) in text for text in texts))
                self.assertTrue(any(frontmatter_value(guide, "description") in text and plain_stretch(first_paragraph_of_body(guide)) in text for text in texts))
                for document in ("start.md", "end.md", "swap-notes.md"):
                    expected = plain_stretch(first_paragraph_of_body((flow / document).read_text(encoding="utf-8")))
                    written = self.wired_files_ending(brand, EXTENDING_PROFILE, Path("flows") / FLOW_FOLDER.name / document)
                    self.assertTrue(any(expected in text for text in written))

    def test_the_settings_document_reaches_the_wired_folder_for_the_brand_it_is_written_in(self) -> None:
        site = read_json(self.folder / PROFILES_FOLDER_NAME / BASE_PROFILE / ENVS_FILE_NAME)["envs"][ENV_NAME]
        documented = [brand for brand in self.brands if (self.library / WIRING_FOLDER / brand / SETTINGS_FILE_NAME).is_file()]
        self.assertTrue(documented)
        for brand in documented:
            with self.subTest(brand=brand):
                document = read_json(self.library / WIRING_FOLDER / brand / SETTINGS_FILE_NAME)
                written = self.wired_files_ending(brand, BASE_PROFILE, Path(SETTINGS_FILE_NAME))
                self.assertTrue(written)
                settings = [value for group in document["enforce"] for value in strings_in(group["settings"])]
                for value in settings:
                    self.assertIn(site if "{{ENV:" in value else value, written[0])

    def test_the_example_atlas_is_an_atlas_with_a_sound_structure(self) -> None:
        example = self.atlas_under_stock()
        self.assertTrue(atlas_settings.is_atlas_folder(self.atlas_folder, example.places, example.settings.module_folder))
        self.assertEqual(atlas.structure_problems(example, os.environ), [])

    def test_the_example_atlas_task_list_is_what_the_script_renders_from_its_tasks(self) -> None:
        example = self.atlas_under_stock()
        tasks = atlas.tasks_folder_of(example)
        rendered = atlas_tasks.render_task_list(atlas_tasks.read_tasks(tasks), example.settings.statuses)
        self.assertEqual((tasks / atlas_tasks.README_NAME).read_text(encoding="utf-8"), rendered)

    def test_the_example_atlas_profile_brings_the_atlas_module_and_its_own_module(self) -> None:
        procedure = (ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / ATLAS_MODULE / ATLAS_PROCEDURE_FILE).read_text(encoding="utf-8")
        description = frontmatter_value(procedure, "description")
        paragraph = first_paragraph_of_body((self.atlas_folder / PROJECT_MODULE_FOLDER_NAME / ATLAS_INSTRUCTIONS_FILE).read_text(encoding="utf-8"))
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertTrue(any(description in text for text in self.wired_texts(brand, ATLAS_FOLDER)))
                self.assertTrue(any(paragraph in text for text in self.wired_texts(brand, ATLAS_FOLDER)))
                self.assertFalse(any(description in text for text in self.wired_texts(brand, BASE_PROFILE)))

    def test_the_varieties_reach_the_wired_folder_of_both_profiles(self) -> None:
        documents = sorted((self.library / VARIETIES_FOLDER).glob("*.md"))
        self.assertEqual(len(documents), 2)
        for brand in self.brands:
            for label in (BASE_PROFILE, EXTENDING_PROFILE):
                with self.subTest(brand=brand, profile=label):
                    joined = "\n".join(self.wired_texts(brand, label))
                    for document in documents:
                        self.assertIn(frontmatter_value(document.read_text(encoding="utf-8"), "description"), joined)

    def test_the_status_line_part_and_the_tables_file_reach_only_the_profile_that_loads_the_organizer(self) -> None:
        script = read_json(self.example_module(ORGANIZER_MODULE) / MODULE_FILE_NAME)["scripts"][TABLES_SCRIPT]
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertEqual(len(self.wired_files_ending(brand, EXTENDING_PROFILE, Path(TABLES_FILE_NAME))), 1)
                self.assertEqual(self.wired_files_ending(brand, BASE_PROFILE, Path(TABLES_FILE_NAME)), [])
                self.assertTrue(any(TABLES_FILE_NAME in text and f" {TABLES_SCRIPT} " in text for text in self.wired_texts(brand, EXTENDING_PROFILE)), script)
                self.assertFalse(any(TABLES_FILE_NAME in text for text in self.wired_texts(brand, BASE_PROFILE)))

    def test_a_removed_stock_module_is_absent_from_the_extending_profile_only(self) -> None:
        description = frontmatter_value((ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / REMOVED_MODULE / REMOVED_PROCEDURE_FILE).read_text(encoding="utf-8"), "description")
        for brand in self.brands:
            with self.subTest(brand=brand):
                self.assertTrue(any(description in text for text in self.wired_texts(brand, BASE_PROFILE)))
                self.assertFalse(any(description in text for text in self.wired_texts(brand, EXTENDING_PROFILE)))

    def test_a_secret_env_reaches_no_wired_folder(self) -> None:
        secrets = read_json(self.folder / PROFILES_FOLDER_NAME / BASE_PROFILE / ENVS_FILE_NAME)["secret_envs"]
        self.assertEqual(secrets, [SECRET_ENV_NAME])
        for brand in self.brands:
            for label in (BASE_PROFILE, EXTENDING_PROFILE):
                with self.subTest(brand=brand, profile=label):
                    self.assertFalse(any(SECRET_ENV_NAME in text for text in self.wired_texts(brand, label)))

    def test_every_example_module_states_the_engines_version(self) -> None:
        version = str(read_engine_version(str(ENGINE_SOURCE_ROOT)))
        module_files = sorted(EXAMPLES_FOLDER.rglob(MODULE_FILE_NAME))
        self.assertTrue(module_files)
        for path in module_files:
            with self.subTest(module=str(path.relative_to(EXAMPLES_FOLDER))):
                self.assertEqual(read_json(path)["engine_version"], version)

    def test_no_example_profile_lists_a_brand(self) -> None:
        profile_files = sorted(EXAMPLES_FOLDER.rglob(PROFILE_FILE_NAME))
        self.assertTrue(profile_files)
        for path in profile_files:
            with self.subTest(profile=str(path.relative_to(EXAMPLES_FOLDER))):
                self.assertFalse(read_json(path).get("brands"))

    def test_the_example_scripts_test_passes(self) -> None:
        script_test = load_python_file(self.library / SCRIPT_TEST_FILE, "example_seed_library_test_list")
        suite = unittest.defaultTestLoader.loadTestsFromModule(script_test)
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
        self.assertTrue(suite.countTestCases())
        self.assertTrue(result.wasSuccessful(), result.failures + result.errors)


if __name__ == "__main__":
    unittest.main()
