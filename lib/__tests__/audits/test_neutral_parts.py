"""Tests of the neutral parts of the engine: the files of a module and of an engine's root that name no brand, and the brands read from the wiring."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Iterable, Set

from lib.audits.inventory import CACHE_FOLDER, FIXTURES_FOLDER, TESTS_FOLDER
from lib.audits.neutral_parts import ENGINE_DOCUMENTS, MODULES_FOLDER, NEUTRAL_ENGINE_FOLDERS, SHARED_WIRING_FOLDER, WIRING_FOLDER, brands_of, neutral_engine_files, neutral_module_files

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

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
            "utils/topic/run.py",
            ".hidden/notes.md",
            f"{WIRING_FOLDER}/README.md",
            f"{WIRING_FOLDER}/_x/notes.md",
            f"{WIRING_FOLDER}/{SHARED_WIRING_FOLDER}/connector.py",
            f"docs/{WIRING_FOLDER}/{BRAND}/notes.md",
            f"content/{WIRING_FOLDER}/{BRAND}/notes.md",
            f"{TESTS_FOLDER}/test_notes.py",
            f"{TESTS_FOLDER}/utils/test_run.py",
            f"{TESTS_FOLDER}/{WIRING_FOLDER}/{SHARED_WIRING_FOLDER}/test_wiring.py",
            f"{TESTS_FOLDER}/utils/{WIRING_FOLDER}/{BRAND}/test_run.py",
            f"{FIXTURES_FOLDER}/planted.md",
            f"{FIXTURES_FOLDER}/utils/planted.md",
            f"{FIXTURES_FOLDER}/{WIRING_FOLDER}/{SHARED_WIRING_FOLDER}/planted.md",
        ]
        left_out = [
            f"{WIRING_FOLDER}/{BRAND}/connector.py",
            f"{WIRING_FOLDER}/{BRAND}/deep/notes.md",
            f"{TESTS_FOLDER}/{WIRING_FOLDER}/{BRAND}/test_connector.py",
            f"{TESTS_FOLDER}/{WIRING_FOLDER}/{BRAND}/deep/test_notes.py",
            f"{FIXTURES_FOLDER}/{WIRING_FOLDER}/{BRAND}/planted.md",
            f"{CACHE_FOLDER}/notes.pyc",
        ]
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            write_files(module, [*neutral, *left_out])
            self.assertEqual(relatives(module, neutral_module_files(module, [BRAND])), set(neutral))

    def test_a_folder_of_wiring_that_is_no_brand_of_the_list_is_neutral(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            write_files(module, [f"{WIRING_FOLDER}/{BRAND}/connector.py"])
            self.assertEqual(relatives(module, neutral_module_files(module, [])), {f"{WIRING_FOLDER}/{BRAND}/connector.py"})


class NeutralEngineFilesTest(unittest.TestCase):
    def test_the_root_files_the_neutral_folders_and_the_documents_are_listed_with_hidden_folders_of_the_documents_only(self) -> None:
        folder_name, document_folder = next(name for name in NEUTRAL_ENGINE_FOLDERS if name not in (FIXTURES_FOLDER, TESTS_FOLDER)), next(name for name in ENGINE_DOCUMENTS if "." not in name)
        document_file = next(name for name in ENGINE_DOCUMENTS if name.endswith(".md"))
        listed = [
            f"{TESTS_FOLDER}/test_engine.py",
            f"{FIXTURES_FOLDER}/topic/{WIRING_FOLDER}/{SHARED_WIRING_FOLDER}/connectors.py",
            f"{folder_name}/code.py",
            f"{folder_name}/{TESTS_FOLDER}/test_code.py",
            f"{folder_name}/{WIRING_FOLDER}/{BRAND}/code.py",
            f"{document_folder}/guide.md",
            f"{document_folder}/.profile/notes.md",
            f"{document_folder}/{WIRING_FOLDER}/{BRAND}/README.md",
            f"{document_folder}/{MODULES_FOLDER}/topic/docs/{WIRING_FOLDER}/{BRAND}/README.md",
            document_file,
            "stray.md",
            "version.json",
            ".gitignore",
        ]
        left_out = [
            f"{folder_name}/{CACHE_FOLDER}/code.pyc",
            f"{folder_name}/.local/state.json",
            f"{FIXTURES_FOLDER}/topic/{WIRING_FOLDER}/{BRAND}/connectors.py",
            f"{document_folder}/{MODULES_FOLDER}/topic/{WIRING_FOLDER}/{BRAND}/README.md",
            f"{MODULES_FOLDER}/topic/README.md",
            f"{MODULES_FOLDER}/topic/{WIRING_FOLDER}/{BRAND}/README.md",
        ]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_files(root, [*listed, *left_out])
            self.assertEqual(relatives(root, neutral_engine_files(root, [BRAND])), set(listed))

    def test_a_folder_or_document_that_is_missing_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(neutral_engine_files(Path(folder), [BRAND]), [])


class BrandsOfTest(unittest.TestCase):
    def test_the_brands_are_the_wiring_folders_but_the_shared_one_and_hidden_or_cache_ones(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / "module"
            for name in (BRAND, SHARED_WIRING_FOLDER, "_cache", ".hidden"):
                (module / WIRING_FOLDER / name).mkdir(parents=True)
            self.assertEqual(brands_of([module, module.parent / "missing"]), [BRAND])


if __name__ == "__main__":
    unittest.main()
