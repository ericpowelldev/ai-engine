"""Tests of the audit `dead_code`: a function that no other code reaches is a finding, however common its name is, and an import, an attribute, a text that code looks up, and the code of the uses reach it."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

dead_code = import_module_file(RULES_FOLDER / "dead_code.py")

# CONSTANTS ---------------------------------------------------------------- #

DEFINITIONS = "def called():\n    return 1\n\n\ndef never_called():\n    return 0\n\n\ndef used_elsewhere():\n    return 2\n\n\nclass Case:\n    def test_it(self):\n        called()\n"
OTHER = "from definitions import used_elsewhere\n\nused_elsewhere()\n"
SHELL = "#!/usr/bin/env bash\nhelper() {\n  echo x\n}\n"

RENDER = "def render():\n    return 1\n"

LIBRARY_CALLED = """import ast
from html.parser import HTMLParser


class Reader(HTMLParser):
    def handle_data(self, data):
        pass

    def never_called(self):
        pass


class Walker(ast.NodeTransformer):
    def visit_Name(self, node):
        return node


class Own:
    def visit_Name(self, node):
        return node


Reader(), Walker(), Own()
"""

# CORE - TESTS ---------------------------------------------------------------- #


class DeadCodeTest(unittest.TestCase):
    def write(self, folder: Path, name: str, text: str) -> Path:
        """Write a file into a folder and give its path."""
        path = folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_only_the_function_that_nothing_names_is_found_and_a_use_in_other_code_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            definitions, other = self.write(folder, "definitions.py", DEFINITIONS), self.write(folder, "other.py", OTHER)
            alone = dead_code.dead_code_findings([definitions], [], folder)
            with_uses = dead_code.dead_code_findings([definitions], [other], folder)
        self.assertEqual({finding.message for finding in alone}, {"no other line names the function never_called", "no other line names the function used_elsewhere"})
        self.assertEqual([finding.message for finding in with_uses], ["no other line names the function never_called"])

    def test_a_definition_in_a_file_outside_the_files_is_never_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            definitions = self.write(folder, "definitions.py", DEFINITIONS)
            self.assertEqual(dead_code.dead_code_findings([], [definitions], folder), [])

    def test_a_shell_function_is_a_definition_too(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            findings = dead_code.dead_code_findings([self.write(folder, "run.sh", SHELL)], [], folder)
        self.assertEqual([(finding.path, finding.line) for finding in findings], [("run.sh", 2)])

    def test_a_method_that_the_standard_library_calls_is_no_finding(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            findings = dead_code.dead_code_findings([self.write(folder, "parts.py", LIBRARY_CALLED)], [], folder)
        self.assertEqual(sorted(finding.message for finding in findings), ["no other line names the function never_called", "no other line names the function visit_Name"])


class ReachTest(unittest.TestCase):
    """The function `render` of `page.py` beside other files that hold the same word."""

    def findings_beside(self, others: Dict[str, str], page: str = RENDER) -> List[str]:
        """Give the messages about `page.py`, with other files as uses."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            texts = {"page.py": page, **others}
            for name, text in texts.items():
                (folder / name).parent.mkdir(parents=True, exist_ok=True)
                (folder / name).write_text(text, encoding="utf-8")
            return [finding.message for finding in dead_code.dead_code_findings([folder / "page.py"], [folder / name for name in others], folder)]

    def test_the_same_word_elsewhere_is_no_use(self) -> None:
        others = {
            "other.py": "from card import render\nimport card\n\nrender()\ncard.render()\n",
            "text.py": '"""Say how to render."""\n\nLABELS = ("render",)\nrender = 1\nprint(render)\n',
            "shape.py": "class Shape:\n    def render(self):\n        return 1\n\n\ndef draw(shape):\n    return shape.render()\n",
        }
        self.assertEqual(self.findings_beside(others), ["no other line names the function render"])

    def test_a_call_of_itself_and_a_local_of_its_name_are_no_use(self) -> None:
        page = "def render(rows):\n    return render(rows)\n\n\ndef _show(render):\n    return render\n\n\n_show(1)\n"
        self.assertEqual(self.findings_beside({}, page), ["no other line names the function render"])

    def test_each_way_to_reach_it_is_a_use(self) -> None:
        for use in (
            "from page import render\n",
            "from . import page\n\npage.render()\n",
            "import page as sheet\n\nCONNECTORS = [sheet.render]\n",
            "sheet = load_python_file(FOLDER / 'page.py')\nsheet.render()\n",
            "def draw(reader):\n    return reader.render()\n",
            "def draw(reader):\n    return getattr(reader, 'render')()\n",
            "READER_FUNCTIONS = ('render',)\n",
        ):
            with self.subTest(use=use):
                self.assertEqual(self.findings_beside({"other.py": use}), [])

    def test_a_method_is_reached_by_an_attribute_of_any_object(self) -> None:
        page = "class Page:\n    def render(self):\n        return 1\n"
        self.assertEqual(self.findings_beside({"other.py": "def draw(page):\n    return page.render()\n"}, page), [])
        self.assertEqual(self.findings_beside({"other.py": "render = 1\nprint(render)\n"}, page), ["no other line names the function render"])

    def test_a_function_that_only_tests_reach_is_found_and_says_so(self) -> None:
        self.assertEqual(self.findings_beside({"__tests__/test_page.py": "from page import render\n"}), ["only tests name the function render"])


if __name__ == "__main__":
    unittest.main()
