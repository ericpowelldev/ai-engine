"""Tests of the script `links`, run in-process in a temporary session whose profile loads fixture modules: the places that name a procedure, an entry, and a document, and the refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from typing import List, Mapping, Sequence, Tuple

from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.names.names import path_key

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LINKS_FOLDER = MODULE_FOLDER / "utils" / "links"
SESSION_CASE_FOLDER = MODULE_FOLDER / "__tests__" / "utils" / "audits"

content_links = load_python_file(LINKS_FOLDER / "content_links.py", once=True)
audit_session_case = load_python_file(SESSION_CASE_FOLDER / "audit_session_case.py", once=True)
make_audit_session = audit_session_case.make_audit_session

# CONSTANTS ---------------------------------------------------------------- #

CLEAN = "clean-module"
FAULTY = "faulty-module"
HANDLER = "notes-handler"

# HELPERS ---------------------------------------------------------------- #


def run_script(arguments: Sequence[str], environ: Mapping[str, str]) -> Tuple[int, List[str], str]:
    """Run the script in-process, giving its exit code, its printed lines, and its errors."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        code = content_links.main(list(arguments), environ)
    return code, output.getvalue().splitlines(), errors.getvalue()


# CORE - TESTS ---------------------------------------------------------------- #


class ContentLinksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.session = make_audit_session([HANDLER, CLEAN, FAULTY])

    @classmethod
    def tearDownClass(cls) -> None:
        cls.session.temporary.cleanup()

    def key_of(self, name: str) -> str:
        """Give the module key that the lines print for a fixture module: made from its folder."""
        return path_key(self.session.modules[name])

    def test_each_place_that_names_a_name_prints_name_by_name(self) -> None:
        code, lines, _errors = run_script(["knead", "Crust", "nowhere"], self.session.environ)
        self.assertEqual(code, 0)
        self.assertEqual(
            lines,
            [
                f"knead: {self.key_of(CLEAN)}: procedures/bake.md:7: procedure",
                f"Crust: {self.key_of(CLEAN)}: content/notes/glaze.json:3: see",
                f"nowhere: {self.key_of(FAULTY)}: procedures/study.md:7: procedure",
            ],
        )

    def test_an_include_is_found_by_its_file_and_by_its_heading_but_never_inside_a_fence(self) -> None:
        by_file = run_script(["docs/oven.md"], self.session.environ)[1]
        by_heading = run_script(["docs/oven.md#Heat"], self.session.environ)[1]
        self.assertEqual(by_file, [f"docs/oven.md: {self.key_of(CLEAN)}: procedures/bake.md:11: include"])
        self.assertEqual(by_heading, [line.replace("docs/oven.md:", "docs/oven.md#Heat:", 1) for line in by_file])
        self.assertEqual(run_script(["docs/absent.md"], self.session.environ)[1], [])

    def test_placeholders_that_name_no_content_are_scanned_but_never_listed_as_links(self) -> None:
        forms = {reference.form for reference in content_links.scan_module(self.session.modules[CLEAN], CLEAN)}
        self.assertEqual(forms, {content_links.FORM_ENV, content_links.FORM_INCLUDE, content_links.FORM_PROCEDURE, content_links.FORM_SCRIPT, content_links.FORM_SEE})
        self.assertEqual(run_script(["tally", "OVEN_HEAT"], self.session.environ)[1], [])

    def test_no_name_or_no_session_exits_with_the_usage_code(self) -> None:
        self.assertEqual(run_script([], self.session.environ)[0], 2)
        environ = {key: value for key, value in self.session.environ.items() if key != WIRED_FOLDER_VARIABLE}
        code, lines, errors = run_script(["knead"], environ)
        self.assertEqual((code, lines), (2, []))
        self.assertIn(WIRED_FOLDER_VARIABLE, errors)


class UtilPlaceholderScanTest(unittest.TestCase):
    def test_scan_module_finds_a_util_outside_a_code_fence_and_never_lists_it_as_a_link(self) -> None:
        placeholder = "{{UTIL:topic/script.py}}"
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "procedures").mkdir()
            (folder / "procedures" / "bake.md").write_text(f"Run {placeholder}.\n\n```\n{placeholder}\n```\n", encoding="utf-8")
            found = content_links.scan_module(folder, "a-module")
        utils = [reference for reference in found if reference.form == content_links.FORM_UTIL]
        self.assertEqual([(reference.name, reference.line) for reference in utils], [("topic/script.py", 1)])
        self.assertEqual(content_links.links_to(found, "topic/script.py"), [])


if __name__ == "__main__":
    unittest.main()
