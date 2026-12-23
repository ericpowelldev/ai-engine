"""Tests of the audit `named_paths`: a backticked path that exists nowhere is a finding, and a text that is no path, a path that exists relative to the document or a root, and a fenced block are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

named_paths = import_module_file(RULES_FOLDER / "named_paths.py")

# HELPERS ---------------------------------------------------------------- #


def write_file(path: Path, lines: List[str]) -> Path:
    """Write lines as a text file, creating the folders above it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# CORE - TESTS ---------------------------------------------------------------- #


class LooksLikePathTest(unittest.TestCase):
    def test_a_slash_or_a_known_suffix_makes_a_path(self) -> None:
        self.assertTrue(named_paths.looks_like_path("docs/readme"))
        self.assertTrue(named_paths.looks_like_path("module.json"))

    def test_a_placeholder_a_wildcard_a_space_a_url_and_a_plain_word_are_no_path(self) -> None:
        for text in ("docs/<name>.md", "docs/*.md", "docs/{a}.md", "run docs/a.md", "https://example.org/a", "word", ""):
            self.assertFalse(named_paths.looks_like_path(text), text)


class NamedPathFindingsTest(unittest.TestCase):
    def test_a_path_that_exists_nowhere_is_found_at_its_line_and_the_others_are_not(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "sibling.md", ["# Sibling"])
            write_file(root / "docs" / "kept.md", ["# Kept"])
            write_file(root / "module" / "inside.md", ["# Inside"])
            document = write_file(
                root / "module" / "docs" / "page.md",
                ["# Page", "Names `missing/file.md` and `../inside.md`.", "Names `docs/kept.md` of the root and `inside.md` of the module and `docs/kept.md#Heading`."],
            )
            findings = named_paths.named_path_findings([document], root, [root, root / "module"])
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("module/docs/page.md", 2)])
        self.assertIn("missing/file.md", findings[0].message)

    def test_a_fenced_block_is_not_read(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            document = write_file(root / "page.md", ["```", "`missing/file.md`", "```", "`missing/other.md`"])
            findings = named_paths.named_path_findings([document], root, [root])
        self.assertEqual([finding.line for finding in findings], [4])


class GenericNameTest(unittest.TestCase):
    def run_audit(self, root: Path, lines: List[str], roots: List[Path]) -> List[str]:
        """Write a document, run the audit over it, and give the texts of its findings."""
        document = write_file(root / "docs" / "page.md", lines)
        return [finding.message for finding in named_paths.named_path_findings([document], root, roots)]

    def test_a_single_part_name_of_the_names_file_is_generic_and_a_longer_path_is_not(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "baseline" / "file_names.py", ['CONFIG_FILE_NAME = "settings.cfg"', 'DATA_FOLDER_NAME = "data"'])
            messages = self.run_audit(root, ["`settings.cfg` `data/` `data/other.md` `x/settings.cfg`"], [root])
        self.assertEqual(len(messages), 2)
        self.assertTrue(any("data/other.md" in message for message in messages))
        self.assertTrue(any("x/settings.cfg" in message for message in messages))

    def test_a_single_part_name_that_exists_under_a_root_is_generic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "deep" / "inside" / "found.md", ["# Found"])
            messages = self.run_audit(root, ["`found.md` `absent.md`"], [root])
        self.assertEqual(len(messages), 1)
        self.assertIn("absent.md", messages[0])

    def test_a_suffix_alone_a_path_outside_a_ratio_and_a_hidden_head_are_generic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            messages = self.run_audit(root, ["`.md` `~/notes/a.md` `/abs/a.md` `2/1` `.hidden/a.json` `<module>/a.md`"], [root])
        self.assertEqual(messages, [])

    def test_a_file_that_code_states_is_one_that_it_writes_and_a_path_into_a_real_folder_is_none(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "code" / "writer.py", ['"""Writes told.json."""', 'PLACE = f"{folder}/written.json"', 'DEEP = "kept/deep.json"', 'GONE = "code/gone.py"'])
            messages = self.run_audit(root, ["`written.json` `kept/` `kept/deep.json` `told.json` `code/gone.py`"], [root])
        self.assertEqual([message.split()[2] for message in messages], ["told.json", "code/gone.py"])

    def test_a_path_of_an_example_and_a_name_of_the_documents_own_example_are_known(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "examples" / "shop" / "content" / "loaf.md", ["# Loaf"])
            messages = self.run_audit(root, ["```", "extends: ../sourdough", "```", "`content/loaf.md` `sourdough/` `rye/` `content/rye.md`"], [root])
        self.assertEqual([message.split()[2] for message in messages], ["rye/", "content/rye.md"])

    def test_an_option_whose_name_ends_as_a_file_is_no_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "module.json", ['{"options": {"sizes": {"md": 1}}}'])
            messages = self.run_audit(root, ["`sizes.md` `other.md`"], [root])
        self.assertEqual([message.split()[2] for message in messages], ["other.md"])

    def test_a_document_of_another_module_counts_only_where_the_line_names_that_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "modules" / "one" / "module.json", ["{}"])
            write_file(root / "modules" / "one" / "features" / "racks" / "rack.py", [""])
            write_file(root / "modules" / "two" / "docs" / "oven.md", ["# Oven"])
            document = write_file(root / "modules" / "one" / "docs" / "page.md", ["`docs/oven.md`", "`docs/oven.md` of the module two", "`racks/rack.py`"])
            findings = named_paths.named_path_findings([document], root, [root / "modules" / "one", root])
        self.assertEqual([finding.line for finding in findings], [1])

    def test_a_path_inside_any_module_of_a_root_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_file(root / "modules" / "one" / "wiring" / "shared" / "a.md", ["# A"])
            messages = self.run_audit(root, ["`wiring/shared/a.md` `wiring/shared/b.md`"], [root])
        self.assertEqual(len(messages), 1)
        self.assertIn("b.md", messages[0])


if __name__ == "__main__":
    unittest.main()
