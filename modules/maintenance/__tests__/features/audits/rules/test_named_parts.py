"""Tests of the audit `named_parts`: a name that a code file lacks, a section that a document lacks, and a document that nothing points to are findings, and a part that its reader finds, a file that is not found, and an emphasized word are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

named_parts = import_module_file(RULES_FOLDER / "named_parts.py")

# CONSTANTS ---------------------------------------------------------------- #

CODE = '''"""Names MENTIONED_ONLY."""

from ovens import BORROWED

OVEN_LIMIT = 3


class Oven:
    heat: int = OVEN_LIMIT

    def bake(self, loaves):
        return loaves, BORROWED
'''

GUIDE = "# Guide\n\n## The `rack`\n\nText.\n\n## Slicing\n\nText.\n"

# CORE - TESTS ---------------------------------------------------------------- #


class NamedPartsTest(unittest.TestCase):
    def findings(self, texts: Dict[str, str], judged: List[str], module: str = "") -> List[str]:
        """Write some files, judge some of them, those of a module from its folder, and give each finding without its excerpt."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for name, text in texts.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            folder = root / module
            readers = [root / name for name in texts if name.endswith(".md")]
            found = named_parts.named_part_findings([folder / name for name in judged], folder, list(dict.fromkeys((folder, root))), readers)
        return [f"{finding.path}:{finding.line} {finding.message.split(', in the line')[0]}" for finding in found]

    def about(self, line: str) -> List[str]:
        """Give the findings about one line of a document beside a code file and a guide."""
        return self.findings({"lib/oven.py": CODE, "guide.md": GUIDE, "page.md": f"# Page\n\n{line}\n"}, ["page.md"])

    def test_a_name_that_the_file_lacks_is_found_and_each_kind_of_name_that_it_defines_is_not(self) -> None:
        self.assertEqual(self.about("`OVEN_CAP` of `lib/oven.py` says it."), ["page.md:3 the name OVEN_CAP is not in lib/oven.py"])
        for name in ("OVEN_LIMIT", "Oven", "Oven.bake", "bake()", "heat", "loaves"):
            self.assertEqual(self.about(f"`{name}` of `lib/oven.py` says it."), [], name)

    def test_a_name_that_the_file_only_imports_or_mentions_is_found(self) -> None:
        self.assertEqual(len(self.about("`BORROWED` of `lib/oven.py` and `MENTIONED_ONLY` in `lib/oven.py`.")), 2)

    def test_each_name_of_a_list_is_judged(self) -> None:
        self.assertEqual(self.about("`OVEN_LIMIT`, `roast`, and `bake` of `lib/oven.py` say it."), ["page.md:3 the name roast is not in lib/oven.py"])

    def test_a_section_that_the_document_lacks_is_found_in_each_form(self) -> None:
        for line in ("(`guide.md`, *Kneading*)", "`guide.md`, section *Kneading*, says it.", "The section *Kneading* of `guide.md` says it.", "The engine's `guide.md`, *Slicing* and *Kneading*."):
            self.assertEqual(self.about(line), ["page.md:3 the section Kneading is not in guide.md"], line)
        self.assertEqual(self.about("(*Kneading*, below)"), ["page.md:3 the section Kneading is not in this document"])

    def test_a_section_that_exists_and_an_emphasized_word_are_not_found(self) -> None:
        for line in ("(`guide.md`, *Slicing*)", "`guide.md`, *The rack*, says it.", "(*Page*, above)", "`guide.md` gives it (*Slicing*).", "`guide.md`, *never* read.", "**Bold.** Text (*as it is*).", "The page has the section *Next* once it is written."):
            self.assertEqual(self.about(line), [], line)

    def test_a_file_that_is_not_found_and_a_code_fence_are_left_out(self) -> None:
        fence = "`" * 3
        self.assertEqual(self.about("`NOTHING` of `lib/gone.py` and `gone.md`, *Nothing*."), [])
        self.assertEqual(self.about(f"{fence}\n`NOTHING` of `lib/oven.py`\n{fence}"), [])

    def test_a_bare_file_name_is_searched_in_the_module_of_the_document(self) -> None:
        texts = {
            "modules/one/module.json": "{}",
            "modules/one/features/racks/oven.py": CODE,
            "modules/two/features/racks/oven.py": "ELSEWHERE = 1\n",
            "modules/one/MAINTENANCE.md": "`OVEN_LIMIT` of `oven.py`, and `ELSEWHERE` of `oven.py`.\n",
        }
        self.assertEqual(self.findings(texts, ["MAINTENANCE.md"], "modules/one"), ["MAINTENANCE.md:1 the name ELSEWHERE is not in oven.py"])

    def test_a_document_of_a_docs_folder_that_no_other_document_names_is_found(self) -> None:
        texts = {
            "modules/one/module.json": "{}",
            "modules/one/README.md": "The oven is in `docs/oven.md`.\n",
            "modules/one/docs/oven.md": "# Oven\n",
            "modules/one/docs/rack.md": "# Rack, `rack.md`\n",
            "modules/one/docs/README.md": "# Documents\n",
            "modules/one/docs/bread.md": "# Bread\n",
            "docs/guide.md": "`modules/one/docs/bread.md` and `rack.md`.\n",
        }
        judged = ["README.md", "docs/oven.md", "docs/rack.md", "docs/README.md", "docs/bread.md"]
        self.assertEqual(self.findings(texts, judged, "modules/one"), ["docs/rack.md:0 no other document points to this document"])

    def test_a_readme_that_points_to_the_whole_docs_folder_counts_unless_the_folder_has_its_own_readme(self) -> None:
        texts = {"modules/one/module.json": "{}", "modules/one/README.md": "`docs/` holds one document per concept.\n", "modules/one/docs/oven.md": "# Oven\n"}
        self.assertEqual(self.findings(texts, ["README.md", "docs/oven.md"], "modules/one"), [])
        with_index = {**texts, "modules/one/docs/README.md": "# Documents\n"}
        self.assertEqual(self.findings(with_index, ["README.md", "docs/oven.md"], "modules/one"), ["docs/oven.md:0 no other document points to this document"])


if __name__ == "__main__":
    unittest.main()
