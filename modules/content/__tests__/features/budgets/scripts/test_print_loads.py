"""Tests of the script `loads`: it prints the loads file of a wired folder, its exit code with `--check`, and a missing wired folder or loads file."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import write_json
from baseline.features.launching.variables import MODULE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.mark import add_mark
from baseline.features.wired_folder.places import places_of
from baseline.file_names import PLACES_PATH
from lib.names.names import path_key
from lib.options.caps import cut_size

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SCRIPT_FOLDER = MODULE_FOLDER / "features" / "budgets" / "scripts"
# The folder of the module that the script is started for, as engine.py run sets it, and the key that names its files in the wired folder.
MODULE_KEY = path_key(MODULE_FOLDER)
ENTRY = {MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER)}
CUT_PERCENT = 30
HARD_CAP = 2000
CHARS_PER_TOKEN = 7

# VARIABLES ---------------------------------------------------------------- #

print_loads = import_module_file(SCRIPT_FOLDER / "print_loads.py")

# HELPERS ---------------------------------------------------------------- #


def load(path: str, chars: int, over: bool, exempt: bool = False, part: str = "body", limit: int = 50) -> dict:
    """Build one judged load of the loads file."""
    hard_limit = HARD_CAP if part == "body" else None
    return {"path": path, "module": "bakery", "module_folder": "/shop/bakery", "module_label": "Bakery", "content_type": "notes", "part": part, "kind": "", "chars": chars, "added_chars": 0, "limit": limit, "amended_limit": limit, "hard_limit": hard_limit, "by_itself": False, "exempt": exempt, "over": over}


def total(path: str, chars: int, limit: int, over: bool) -> dict:
    """Build one judged always-on total of the loads file."""
    return {"path": path, "chars": chars, "limit": limit, "amended_limit": limit, "hard_limit": HARD_CAP, "over": over}


# CORE - TESTS ---------------------------------------------------------------- #


class PrintLoadsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.wired = Path(temporary.name)
        places = places_of(self.wired / "profile", self.wired / "engine", {MODULE_KEY: MODULE_FOLDER})
        write_json(self.wired / PLACES_PATH, places.to_dict())
        self.loads_file = self.wired / places.wired_module_file(MODULE_KEY, print_loads.LOADS_FILE_NAME)

    def write_loads(self, loads: list, totals: list) -> None:
        """Write a loads file into the temporary wired folder."""
        target = self.loads_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"loads": loads, "always_on_totals": totals, "cut_percent": CUT_PERCENT, "chars_per_token": CHARS_PER_TOKEN}), encoding="utf-8")

    def run_script(self, argv: list, environ: dict) -> tuple:
        """Run the script, giving its exit code and what it printed."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(io.StringIO()):
            code = print_loads.main(argv, environ)
        return code, printed.getvalue().splitlines()

    def test_the_session_s_wired_folder_is_read_and_check_exits_one_for_a_load_over_its_limit(self) -> None:
        self.write_loads([load("a.md", 60, True), load("b.md", 10, False, exempt=True)], [])
        code, lines = self.run_script(["--check"], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertEqual(code, FAILURE_EXIT_CODE)
        self.assertTrue(lines[0].endswith("OVER") and "exempt from the soft cap" in lines[1])
        self.assertIn(f"hard cap {HARD_CAP} ({HARD_CAP - 10} left)", lines[1])
        self.assertIn("over the soft cap of 50", lines[-1])
        self.assertIn(f"at most {cut_size(50, CUT_PERCENT)} characters", lines[-1])
        self.assertNotIn("bakery,", "".join(lines))

    def test_an_always_on_total_over_its_limit_fails_the_check_and_without_check_the_exit_is_zero(self) -> None:
        self.write_loads([load("a.md", 10, False)], [total("main.md", 90, 80, True)])
        session = {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(self.run_script(["--check"], session)[0], FAILURE_EXIT_CODE)
        self.assertEqual(self.run_script([], session)[0], 0)

    def test_the_tokens_are_estimated_by_the_loads_file_and_a_file_without_a_usable_number_is_not_read(self) -> None:
        session = {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.write_loads([load("a.md", CHARS_PER_TOKEN * 3 + 1, False)], [])
        self.assertIn("about 4 tokens", self.run_script([], session)[1][0])
        data = json.loads(self.loads_file.read_text(encoding="utf-8"))
        for value in (0, "4", None):
            with self.subTest(value=value):
                self.loads_file.write_text(json.dumps({**data, "chars_per_token": value}), encoding="utf-8")
                self.assertEqual(self.run_script([], session)[0], USAGE_EXIT_CODE)

    def test_a_file_whose_loads_or_totals_lack_a_field_is_not_read(self) -> None:
        for name, build in (("amended_limit", lambda items: (items, [])), ("over", lambda items: ([], items))):
            with self.subTest(name=name):
                item = load("a.md", 10, False)
                del item[name]
                self.write_loads(*build([item]))
                self.assertEqual(self.run_script(["--check"], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})[0], USAGE_EXIT_CODE)

    def test_an_amended_text_shows_what_is_left_for_the_whole_where_both_limits_are_equal(self) -> None:
        self.write_loads([{**load("a.md", 45, False, limit=50), "added_chars": 20}], [])
        _, lines = self.run_script([], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertIn("soft cap 50 (25 left), amended cap 50 (5 left)", lines[0])

    def change(self, path: str, after: str, before: str = None, extra: tuple = ()) -> tuple:
        """Run the script for a change to a wired file, with the texts written to files."""
        argv = ["--path", path, *extra]
        for option, text in (("--after", after), ("--before", before)):
            if text is not None:
                file = self.wired / f"{option[2:]}.txt"
                file.write_text(text + "\n", encoding="utf-8")
                argv += [option, str(file)]
        return self.run_script(argv, {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})

    def write_skill(self) -> None:
        """Write a wired skill file, with the mark of the wiring, and its two loads."""
        text = '---\nname: "bake"\ndescription: "Bake bread."\n---\n\nKnead the dough.\n'
        (self.wired / "skill.md").write_text(add_mark("skill.md", text, "bakery", "write_skills"), encoding="utf-8")
        loads = [load("skill.md", 11, False, part="description", limit=20), load("skill.md", 16, False, limit=30)]
        self.write_loads(loads, [])

    def test_a_replaced_text_counts_toward_the_cap_of_the_part_that_holds_it(self) -> None:
        self.write_skill()
        code, lines = self.change("skill.md", "Bake rye bread.", "Bake bread.", ("--check",))
        self.assertEqual(code, 0)
        self.assertEqual(len(lines), 1)
        for text in ("description of notes", "11 -> 15", "soft cap 20 (5 left)"):
            self.assertIn(text, lines[0])
        code, lines = self.change(str(self.wired / "skill.md"), "Knead the dough for ten long minutes.", "Knead the dough.", ("--check",))
        self.assertEqual(code, FAILURE_EXIT_CODE)
        for text in ("body of notes", "16 -> 37", "soft cap 30 (over by 7)", f"hard cap {HARD_CAP}"):
            self.assertIn(text, lines[0])
        self.assertIn(f"at most {cut_size(30, CUT_PERCENT)} characters", lines[-1])

    def test_the_report_says_how_far_below_a_cap_a_cut_goes(self) -> None:
        self.write_loads([load("a.md", 10, False)], [])
        _, lines = self.run_script([], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})
        self.assertIn(f"less {CUT_PERCENT}%", lines[-1])

    def test_a_text_in_both_the_description_and_the_body_says_that_only_one_may_count(self) -> None:
        (self.wired / "skill.md").write_text('---\ndescription: "Bake bread."\n---\n\nBake bread.\n', encoding="utf-8")
        self.write_loads([load("skill.md", 11, False, part="description", limit=20), load("skill.md", 11, False, limit=30)], [])
        _, lines = self.change("skill.md", "Bake rye bread.", "Bake bread.")
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertIn("counts only if", line)

    def test_added_text_counts_toward_the_body_and_a_size_over_the_hard_cap_names_it_alone(self) -> None:
        self.write_skill()
        _, lines = self.change("skill.md", "x" * HARD_CAP)
        self.assertEqual(len(lines), 2)
        self.assertIn("body of notes", lines[0])
        self.assertNotIn("soft cap", "".join(lines))
        self.assertIn("may not work as expected", lines[1])

    def test_a_change_to_always_on_text_counts_toward_the_file_s_total(self) -> None:
        (self.wired / "main.md").write_text("Rule one.\n", encoding="utf-8")
        self.write_loads([load("main.md", 9, False, part="always_on", limit=None)], [total("main.md", 9, 12, False)])
        _, lines = self.change("main.md", "Rule number one.", "Rule one.")
        self.assertIn("always-on text in main.md: 9 -> 16", lines[0])
        self.assertIn(f"at most {cut_size(12, CUT_PERCENT)} characters", lines[-1])

    def test_a_change_to_an_amendment_counts_toward_the_whole_and_not_toward_the_own_size(self) -> None:
        (self.wired / "skill.md").write_text("Knead the dough.\n", encoding="utf-8")
        judged = {**load("skill.md", 16, False, limit=20), "kind": "glaze", "added_chars": 0, "amended_limit": 40}
        self.write_loads([judged], [])
        _, lines = self.change("skill.md", "x" * 10)
        for text in ("body (glaze) of notes", "16 -> 26 characters,", "soft cap 20 (over by 6)", "amended cap 40 (14 left)"):
            self.assertIn(text, lines[0])
        code, lines = self.change("skill.md", "x" * 10, extra=("--amendment", "--check"))
        self.assertEqual((code, len(lines)), (0, 1))
        for text in ("16 -> 26 characters (10 added by amendments)", "soft cap 20 (4 left)", "amended cap 40 (14 left)"):
            self.assertIn(text, lines[0])
        _, lines = self.change("skill.md", "x" * 30, extra=("--amendment",))
        self.assertIn("with the 30 characters that amendments added", lines[-1])
        with self.assertRaises(SystemExit):
            self.run_script(["--amendment"], {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)})

    def test_a_change_to_a_text_that_is_judged_by_itself_leaves_the_total_of_its_file(self) -> None:
        (self.wired / "main.md").write_text("Rule one.\n", encoding="utf-8")
        judged = {**load("main.md", 9, False, part="always_on"), "hard_limit": HARD_CAP, "kind": "card", "by_itself": True}
        self.write_loads([judged], [total("main.md", 3, 12, False)])
        _, lines = self.change("main.md", "Rule number one.", "Rule one.")
        self.assertEqual(len(lines), 1)
        self.assertIn("always_on (card) of notes", lines[0])

    def test_a_wrong_change_exits_with_the_usage_code(self) -> None:
        self.write_skill()
        for path, after, before in (("other.md", "a", None), ("../skill.md", "a", None), ("skill.md", "a", "Not there."), ("skill.md", "a", "")):
            with self.subTest(path=path, before=before):
                self.assertEqual(self.change(path, after, before)[0], USAGE_EXIT_CODE)
        session = {**ENTRY, WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(self.run_script(["--path", "skill.md", "--after", str(self.wired / "missing.txt")], session)[0], USAGE_EXIT_CODE)
        for argv in (["--path", "skill.md"], ["--after", "a"], ["--before", "a"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit) as raised:
                self.run_script(argv, session)
            self.assertEqual(raised.exception.code, USAGE_EXIT_CODE)

    def test_no_wired_folder_no_module_folder_or_no_loads_file_of_the_module_exit_with_the_usage_code(self) -> None:
        self.assertEqual(self.run_script([], ENTRY)[0], USAGE_EXIT_CODE)
        wired = {WIRED_FOLDER_VARIABLE: str(self.wired)}
        self.assertEqual(self.run_script([], {**ENTRY, **wired})[0], USAGE_EXIT_CODE)
        self.write_loads([load("a.md", 10, False)], [])
        self.assertEqual(self.run_script([], wired)[0], USAGE_EXIT_CODE)
        self.assertEqual(self.run_script([], {**wired, MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER.parent / "other-module")})[0], USAGE_EXIT_CODE)


if __name__ == "__main__":
    unittest.main()
