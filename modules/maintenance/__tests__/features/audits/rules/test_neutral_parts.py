"""Tests of the neutral parts of the engine: the files of a module and of an engine's root that name no brand, and the brands read from the wiring."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Iterable, Set

from baseline.features.modules.declaration import FEATURES_FOLDER_NAME
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import MODULES_FOLDER_NAME

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

files = import_module_file(RULES_FOLDER / "files.py")
neutral_parts = import_module_file(RULES_FOLDER / "neutral_parts.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

# The wiring folder of a made-up feature, relative to its module.
WIRING = f"{FEATURES_FOLDER_NAME}/till/{neutral_parts.WIRING_FOLDER}"

# HELPERS ---------------------------------------------------------------- #


def write_files(root: Path, relatives: Iterable[str]) -> None:
    """Write each file of the relative paths, creating its folders."""
    for relative in relatives:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"The {BRAND} agent.\n", encoding="utf-8")


def relatives(root: Path, paths: Iterable[Path]) -> Set[str]:
    """Give the paths relative to a root, with forward slashes."""
    return {path.relative_to(root).as_posix() for path in paths}


# CORE - TESTS ---------------------------------------------------------------- #


class NeutralModuleFilesTest(unittest.TestCase):
    def test_a_module_is_neutral_whole_except_its_brand_wiring_and_caches_with_its_tests_and_fixtures_included(self) -> None:
        neutral = [
            "notes.md",
            "docs/guide.md",
            ".hidden/notes.md",
            f"{WIRING}/README.md",
            f"{WIRING}/_x/notes.md",
            f"{WIRING}/{neutral_parts.SHARED_WIRING_FOLDER}/connector.py",
            f"{FEATURES_FOLDER_NAME}/{neutral_parts.WIRING_FOLDER}/{BRAND}/notes.md",
            f"{neutral_parts.WIRING_FOLDER}/{BRAND}/notes.md",
            f"content/{neutral_parts.WIRING_FOLDER}/{BRAND}/notes.md",
            "content/settings/another.json",
            f"content/notes/{BRAND}.json",
            f"{files.TESTS_FOLDER}/test_notes.py",
            f"{files.TESTS_FOLDER}/{WIRING}/{neutral_parts.SHARED_WIRING_FOLDER}/test_wiring.py",
            f"{files.FIXTURES_FOLDER}/planted.md",
            f"{files.FIXTURES_FOLDER}/{WIRING}/{neutral_parts.SHARED_WIRING_FOLDER}/planted.md",
        ]
        left_out = [
            f"content/settings/{BRAND}.json",
            f"{files.FIXTURES_FOLDER}/planted/content/settings/{BRAND}.json",
            f"{WIRING}/{BRAND}/connector.py",
            f"{WIRING}/{BRAND}/deep/notes.md",
            f"{files.TESTS_FOLDER}/{WIRING}/{BRAND}/test_connector.py",
            f"{files.TESTS_FOLDER}/{WIRING}/{BRAND}/deep/test_notes.py",
            f"{files.FIXTURES_FOLDER}/{WIRING}/{BRAND}/planted.md",
            f"{files.CACHE_FOLDER}/notes.pyc",
        ]
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            write_files(module, [*neutral, *left_out])
            self.assertEqual(relatives(module, neutral_parts.neutral_module_files(module, [BRAND])), set(neutral))

    def test_a_folder_of_wiring_that_is_no_brand_of_the_list_is_neutral(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            write_files(module, [f"{WIRING}/{BRAND}/connector.py"])
            self.assertEqual(relatives(module, neutral_parts.neutral_module_files(module, [])), {f"{WIRING}/{BRAND}/connector.py"})


class NeutralEngineFilesTest(unittest.TestCase):
    def test_the_root_files_the_neutral_folders_and_the_documents_are_listed_with_hidden_folders_of_the_documents_only(self) -> None:
        folder_name, document_folder = next(name for name in neutral_parts.NEUTRAL_ENGINE_FOLDERS if name not in (files.FIXTURES_FOLDER, files.TESTS_FOLDER)), next(name for name in neutral_parts.ENGINE_DOCUMENTS if "." not in name)
        document_file = next(name for name in neutral_parts.ENGINE_DOCUMENTS if name.endswith(".md"))
        listed = [
            f"{files.TESTS_FOLDER}/test_engine.py",
            f"{files.FIXTURES_FOLDER}/topic/{WIRING}/{neutral_parts.SHARED_WIRING_FOLDER}/connectors.py",
            f"{folder_name}/code.py",
            f"{folder_name}/{files.TESTS_FOLDER}/test_code.py",
            f"{folder_name}/{WIRING}/{BRAND}/code.py",
            f"{document_folder}/guide.md",
            f"{document_folder}/.profile/notes.md",
            f"{document_folder}/{neutral_parts.WIRING_FOLDER}/{BRAND}/README.md",
            document_file,
            "stray.md",
            "version.json",
            ".gitignore",
        ]
        left_out = [
            f"{folder_name}/{files.CACHE_FOLDER}/code.pyc",
            f"{folder_name}/.local/state.json",
            f"{files.FIXTURES_FOLDER}/topic/{WIRING}/{BRAND}/connectors.py",
            f"{document_folder}/{MODULES_FOLDER_NAME}/topic/{WIRING}/{BRAND}/README.md",
            f"{MODULES_FOLDER_NAME}/topic/README.md",
            f"{MODULES_FOLDER_NAME}/topic/{WIRING}/{BRAND}/README.md",
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_files(root, [*listed, *left_out])
            self.assertEqual(relatives(root, neutral_parts.neutral_engine_files(root, [BRAND])), set(listed))

    def test_a_folder_or_document_that_is_missing_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(neutral_parts.neutral_engine_files(Path(folder), [BRAND]), [])


class BrandsOfTest(unittest.TestCase):
    def test_the_brands_are_the_wiring_folders_but_the_shared_one_and_hidden_or_cache_ones(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            for name in (BRAND, neutral_parts.SHARED_WIRING_FOLDER, "_cache", ".hidden"):
                (module / WIRING / name).mkdir(parents=True)
            self.assertEqual(neutral_parts.brands_of([module, module.parent / "missing"]), [BRAND])


if __name__ == "__main__":
    unittest.main()
