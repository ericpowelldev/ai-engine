"""Tests of the audit `engine_words`: a word in place of the engine's own a word of history, and words of an older form are findings in a document, a comment, and a docstring, the last also in the names and the texts of code, and an ordinary use, code, a brand's own part, and the changelog are not."""

# IMPORTS ---------------------------------------------------------------- #

import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

engine_words = import_module_file(RULES_FOLDER / "engine_words.py")

# CONSTANTS ---------------------------------------------------------------- #

FENCE = "`" * 3
CODE = '''"""Say what the user wants."""

# Kept for older profiles.
WORD = "the user"  # as the user types it


def show(text):
    """Show a text.

    The user reads it."""
    return "the user"
'''

# CORE - TESTS ---------------------------------------------------------------- #


class WordProblemsTest(unittest.TestCase):
    def test_a_word_in_place_of_the_engines_own_is_found_with_the_engines_word(self) -> None:
        for line, own_word in (
            ("The user picks it.", "architect"),
            ("It compiles the profile.", "wire"),
            ("A plug-in brings it.", "module"),
            ("Each built-in module has one.", "stock module"),
            ("A content type of its own.", "content-type"),
            ("The hand-off holds it.", "handoff"),
            ("It writes the output folder.", "wired folder"),
        ):
            with self.subTest(line=line):
                self.assertEqual([problem.rpartition(", ")[2] for _start, problem in engine_words.word_problems(line, False)], [own_word])

    def test_a_word_of_history_or_of_a_plan_is_found(self) -> None:
        for line in ("It was previously a list.", "It used to be a list.", "This was renamed from `old`.", "Kept so that older profiles still work.", "It will be replaced soon.", "A legacy form.", "For now it is a list."):
            with self.subTest(line=line):
                self.assertEqual(len(engine_words.word_problems(line, False)), 1)

    def test_an_ordinary_use_is_not_found(self) -> None:
        for line in (
            "It waits until it is no longer the newest.",
            "The key is used to find it.",
            "A part that is renamed leaves no trace.",
            "It pulls a later version.",
            "A user prompt, the user name of a host, and the home of the user running it.",
            "It makes the part a user of the form.",
            "The admin password of the test database.",
            "The text will be handed.",
            "The word `plug-in` and the key `legacy`.",
            "The agent module installs no plug-in.",
        ):
            with self.subTest(line=line):
                self.assertEqual(engine_words.word_problems(line, False), [])

    def test_words_of_an_older_form_that_something_still_serves_are_found(self) -> None:
        for line in (
            "It reads the old form too.",
            "Older shelf files hold a flat list.",
            "It takes the earlier spelling of the key.",
            "It falls back to the original key.",
            "It is kept for compatibility.",
            "It is backward compatible.",
            "The key `size` still works.",
            "It takes both the old and the new spelling.",
            "It is kept until every profile is converted.",
            "Some modules may still have the flat list.",
            "The key was called `size` before.",
            "A profile that was made with version 1 is read.",
            "Modules built against an earlier release load.",
            "Existing profiles do not have to change.",
        ):
            with self.subTest(line=line):
                self.assertEqual([problem.partition(",")[0] for _start, problem in engine_words.word_problems(line, False)], ["speaks of an older form"])

    def test_something_old_that_nothing_serves_is_not_found(self) -> None:
        for line in (
            "The previous log lists the files.",
            "The old text is replaced by the new one.",
            "An old Python is refused.",
            "The variables of an earlier session are cleared.",
            "A lock that is older than the limit is stale.",
            "An item of a later module replaces that of an earlier module.",
            "It prints the old and the new version.",
            "A profile written for the old version needs a change.",
            "What lies beneath keeps the old folder.",
            "The mark is still valid.",
            "Nothing supports an older form of the file.",
            "There is no trace of its old name.",
        ):
            with self.subTest(line=line):
                self.assertEqual(engine_words.word_problems(line, False), [])

    def test_no_word_of_the_engine_is_itself_a_word_to_replace(self) -> None:
        for pattern, own_word in ((engine_words.as_words(word.pattern), word.engine_word) for word in engine_words.OTHER_WORDS):
            self.assertIsNone(pattern.search(own_word), own_word)


class EngineWordFindingsTest(unittest.TestCase):
    def places(self, name: str, text: str, folder_name: str = "module") -> List[Tuple[str, int]]:
        """Give the place of each finding in one file."""
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / folder_name
            (folder / name).parent.mkdir(parents=True)
            (folder / name).write_text(text, encoding="utf-8")
            return [(finding.path, finding.line) for finding in engine_words.engine_word_findings([folder / name], folder)]

    def test_a_document_is_judged_outside_its_fences(self) -> None:
        self.assertEqual(self.places("page.md", f"The user reads.\n{FENCE}\nThe user reads.\n{FENCE}\n"), [("page.md", 1)])

    def test_the_comments_and_docstrings_of_code_are_judged_and_its_values_are_not(self) -> None:
        self.assertEqual([line for _path, line in self.places("code.py", CODE)], [1, 3, 4, 10])
        self.assertEqual(self.places("run.sh", "#!/bin/sh\n# the user runs it\necho 'the user'\n"), [("run.sh", 2)])

    def test_the_names_and_the_texts_of_code_are_judged_for_words_of_an_older_form(self) -> None:
        code = 'OLD_KEYS = 1\n\n\ndef read_legacy_shelf(compat, old_text):\n    previousLayout = "legacy"\n    return "the old name of the key"\n\n\ndef read(previous_log):\n    return OLD_KEYS\n'
        self.assertEqual(sorted(line for _path, line in self.places("code.py", code)), [1, 4, 4, 5, 6])

    def test_the_audits_may_name_what_they_look_for_and_serve_no_older_form_themselves(self) -> None:
        text = "It looks for an older form.\nIt is kept for older profiles.\n"
        self.assertEqual(self.places("features/audits/README.md", text), [("features/audits/README.md", 2)])
        self.assertEqual(self.places("docs/audits.md", text), [("docs/audits.md", 2)])
        self.assertEqual(len(self.places("docs/shelf.md", text)), 2)

    def test_the_parts_of_a_brand_use_the_words_of_its_product(self) -> None:
        text = "Installs each plug-in.\n"
        self.assertEqual(self.places("features/a/wiring/brandx/README.md", text), [])
        self.assertEqual(self.places("README.md", text, "agent-brandx"), [])
        self.assertEqual(len(self.places("features/a/wiring/shared/README.md", text)), 1)

    def test_the_changelog_is_left_out(self) -> None:
        self.assertEqual(self.places("changelog.md", "The form was previously a list.\n"), [])


if __name__ == "__main__":
    unittest.main()
