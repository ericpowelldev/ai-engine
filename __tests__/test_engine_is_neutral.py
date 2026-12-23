"""The part of the engine's neutrality that the audits do not judge, since `test_principles.py` runs them: no product word in a fixtures folder below the root, and no address of mail or home folder in a file that an audit does not read.

An audit reads text files by their suffix and enters no hidden folder, and the scan for product words leaves out every fixtures folder. The brands are data: the names of the folders of the modules' `wiring/`, other than the one for every brand.
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path
from typing import List, Sequence

from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_ROOT as BASE_ENGINE_ROOT, MODULES_FOLDER_NAME

AUDITS_FOLDER = Path(BASE_ENGINE_ROOT) / MODULES_FOLDER_NAME / "maintenance" / "features" / "audits"

target = import_module_file(AUDITS_FOLDER / "target.py")
brand_words = import_module_file(AUDITS_FOLDER / "rules" / "brand_words.py")
files = import_module_file(AUDITS_FOLDER / "rules" / "files.py")
machine_paths = import_module_file(AUDITS_FOLDER / "rules" / "machine_paths.py")
neutral_parts = import_module_file(AUDITS_FOLDER / "rules" / "neutral_parts.py")
personal_data = import_module_file(AUDITS_FOLDER / "rules" / "personal_data.py")

# CONSTANTS ---------------------------------------------------------------- #

ENGINE_ROOT = Path(BASE_ENGINE_ROOT)
MODULES_FOLDER = ENGINE_ROOT / MODULES_FOLDER_NAME
SET_APART_AT_ROOT = (files.FIXTURES_FOLDER, files.TESTS_FOLDER)

# HELPERS ---------------------------------------------------------------- #


def module_folders() -> List[Path]:
    """List the folders of the engine's modules, in name order, leaving out caches and hidden folders."""
    return sorted(path for path in MODULES_FOLDER.iterdir() if path.is_dir() and path.name != files.CACHE_FOLDER and not path.name.startswith("."))


def described_engine_files(brands: Sequence[str]) -> List[Path]:
    """List the neutral files of the engine outside the root's tests and fixtures."""
    return [path for path in neutral_parts.neutral_engine_files(ENGINE_ROOT, brands) if path.relative_to(ENGINE_ROOT).parts[0] not in SET_APART_AT_ROOT]


def files_in(module: Path) -> List[Path]:
    """List every file of a module, leaving out caches and hidden folders."""
    found = []
    for path in sorted(module.rglob("*")):
        folders = path.relative_to(module).parts[:-1]
        if path.is_file() and not any(part == files.CACHE_FOLDER or part.startswith(".") for part in folders):
            found.append(path)
    return found


def read_by_an_audit(folder: Path, is_engine: bool) -> List[Path]:
    """List the files that the audits of personal data and machine paths read for a target."""
    return target.AuditTarget(folder, folder.name, is_engine).files(with_fixtures=True, with_set_apart=True)


def files_that_no_audit_reads(brands: Sequence[str]) -> List[Path]:
    """List the neutral files of the engine and the files of the modules that the audits of personal data and machine paths leave out."""
    unread = set(described_engine_files(brands)) - set(read_by_an_audit(ENGINE_ROOT, True))
    for module in module_folders():
        unread |= set(files_in(module)) - set(read_by_an_audit(module, False))
    return sorted(unread)


# CORE - TESTS ---------------------------------------------------------------- #


class EngineIsNeutralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.modules = module_folders()
        cls.brands = neutral_parts.brands_of(cls.modules)

    def test_the_scans_of_the_audits_have_brands_folders_and_documents_to_read(self) -> None:
        self.assertTrue(self.brands)
        self.assertTrue(all((ENGINE_ROOT / name).is_dir() for name in neutral_parts.NEUTRAL_ENGINE_FOLDERS))
        self.assertTrue(all((ENGINE_ROOT / name).exists() for name in neutral_parts.ENGINE_DOCUMENTS))

    def test_no_fixtures_folder_below_the_root_holds_a_product_word(self) -> None:
        described = described_engine_files(self.brands)
        unscanned = sorted(set(described) - set(brand_words.described_files(described, ENGINE_ROOT)))
        matchers = brand_words.product_word_matchers(brand_words.product_words_of(self.modules))
        found = [
            f"{path.relative_to(ENGINE_ROOT).as_posix()}:{number}: {word}"
            for path in unscanned
            for number, line in enumerate(files.read_lines(path), start=1)
            for word, pattern in matchers.items()
            if pattern.search(line)
        ]
        self.assertEqual([], found)

    def test_no_file_that_an_audit_leaves_unread_holds_an_address_or_a_home_folder(self) -> None:
        found = [
            f"{path.relative_to(ENGINE_ROOT).as_posix()}:{number}: {message}"
            for path in files_that_no_audit_reads(self.brands)
            for number, line in enumerate(files.read_lines(path), start=1)
            for message in [personal_data.mail_finding(line), *machine_paths.path_messages(line)]
            if message
        ]
        self.assertEqual([], found)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
