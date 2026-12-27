"""Tests of the wrap state script: the state of a session with its repos and leftovers, and what is still printed when a part is missing."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import time
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import write_stock_profile
from baseline.__tests__.features.entry.scripts.temporary_git import commit_all, git, make_repository
from baseline.file_names import PROFILE_FILE_NAME, PROJECT_MODULE_FOLDER_NAME, WIRING_LOG_PATH
from lib.__tests__.links import make_link
from lib.files.python_file import load_python_file
from lib.options.settings_file import TRANSCRIPT_READER_KEY
from lib.sessions.folders import make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE, VALUES_FILE_NAME, set_value

kit = load_python_file(Path(__file__).resolve().parent / "wrap_test_case.py", once=True)

SESSION = kit.SESSION
wrap_state = kit.wrap_state
write = kit.write

# HELPERS ---------------------------------------------------------------- #


def items_under(out: str, title: str) -> List[str]:
    """Give the lines that stand further in below the first line that starts with a title, or none without such a line."""
    lines = out.splitlines()
    first = next((number for number, line in enumerate(lines) if line.strip().startswith(title)), len(lines))
    depth = len(lines[first]) - len(lines[first].lstrip()) if first < len(lines) else 0
    items: List[str] = []
    for line in lines[first + 1 :]:
        if len(line) - len(line.lstrip()) <= depth:
            break
        items.append(line.strip())
    return items


# CORE - TESTS ---------------------------------------------------------------- #


class WrapStateTest(kit.WrapTestCase):
    def test_the_state_lists_the_kept_values_and_the_files_changed_in_each_scanned_folder_leaving_out_what_the_scan_skips(self) -> None:
        set_value(self.sessions, SESSION, "flow", "standard")
        other = self.root / "other"
        expected = [write(self.work / "a.txt"), write(self.work / PROJECT_MODULE_FOLDER_NAME / "log.md"), write(other / "b.txt")]
        write(self.work / ".hidden" / "c.txt")
        write(self.work / "wired" / WIRING_LOG_PATH)
        write(self.work / "wired" / "d.txt")
        make_link(other, self.work / "linked")
        code, out, _error = self.run_script(wrap_state, ["--folder", str(other)])
        self.assertEqual(code, 0)
        self.assertIn(f"Session: {SESSION}", out)
        self.assertIn("  flow: standard", out)
        listed = sorted(line.split(" (")[0].strip() for line in out.splitlines() if line.startswith(f"  {self.root}"))
        self.assertEqual(listed, sorted(str(path) for path in expected))

    def test_the_session_began_at_the_time_in_its_folders_name(self) -> None:
        started = 1_000_000
        self.session_folder.rmdir()
        make_session_folder(self.sessions, SESSION, started)
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertIn(f"Began: {wrap_state.stamp(started)}", out)

    def test_a_damaged_values_file_is_named_and_the_state_goes_on(self) -> None:
        write(self.session_folder / VALUES_FILE_NAME).write_text("{broken", encoding="utf-8")
        changed = write(self.work / "a.txt")
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertIn(VALUES_FILE_NAME, out)
        self.assertIn(str(changed), out)

    def test_the_scan_of_a_folder_leaves_out_the_sessions_folder(self) -> None:
        write(self.session_folder / "values-note.txt")
        code, out, _error = self.run_script(wrap_state, ["--folder", str(self.sessions.parent)])
        self.assertEqual(code, 0)
        self.assertNotIn("values-note.txt", out)

    def test_without_a_session_the_state_lists_recent_changes_and_no_values(self) -> None:
        changed = write(self.work / "a.txt")
        environ = {name: value for name, value in self.environ.items() if name != SESSION_ID_VARIABLE}
        code, out, _error = self.run_script(wrap_state, [], environ)
        self.assertEqual(code, 0)
        self.assertIn("Session: none", out)
        self.assertNotIn("Kept values", out)
        self.assertIn(str(changed), out)

    def test_a_list_stops_at_the_profiles_limit_of_lines_and_counts_the_rest(self) -> None:
        write_stock_profile(self.engine, limits={"script_output": {"wrap_lines": 2}})
        for name in ("a.txt", "b.txt", "c.txt"):
            write(self.work / name)
        code, out, _error = self.run_script(wrap_state, [])
        self.assertEqual(code, 0)
        self.assertEqual(sum(line.startswith(f"  {self.root}") for line in out.splitlines()), 2)
        self.assertIn("  and 1 more", out)

    def test_a_profile_that_cannot_be_resolved_exits_2_and_prints_no_state(self) -> None:
        (self.root / "profile" / PROFILE_FILE_NAME).unlink()
        code, out, error = self.run_script(wrap_state, [])
        self.assertEqual((code, out), (wrap_state.NO_SESSION_EXIT_CODE, ""))
        self.assertIn("wrap_state.py", error)
        self.assertNotIn("no session", error)

    def test_a_session_that_cannot_be_used_exits_2_with_its_reason(self) -> None:
        cases = [
            (["--session", "../escape"], self.environ),
            (["--session", "unknown"], self.environ),
            ([], {SESSION_ID_VARIABLE: SESSION}),
        ]
        for argv, environ in cases:
            with self.subTest(argv=argv, environ=environ):
                code, out, error = self.run_script(wrap_state, argv, environ)
                self.assertEqual((code, out), (wrap_state.NO_SESSION_EXIT_CODE, ""))
                self.assertIn("no session", error)


# CORE - TESTS OF A WHOLE SESSION ---------------------------------------------------------------- #


class WholeSessionTest(kit.WrapTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.write_settings()
        self.temporary = self.sessions.parent / "~tmp"

    def git(self, folder: Path, *arguments: str) -> str:
        """Run git in a folder with the test's own configuration."""
        return git(folder, *arguments, environment=self.git_environment)

    def clone_work(self) -> Path:
        """Make the working folder a clone of a repo with one commit, and give that repo."""
        origin = self.root / "origin"
        make_repository(origin, self.git_environment)
        write(origin / "first.txt")
        commit_all(origin, self.git_environment)
        self.git(self.work, "clone", "--quiet", str(origin), ".")
        return origin

    def run_state(self, *arguments: str) -> str:
        """Run the script and give what it prints."""
        code, out, _error = self.run_script(wrap_state, list(arguments))
        self.assertEqual(code, 0)
        return out

    def test_the_state_tells_the_sessions_files_and_branches_from_those_of_others(self) -> None:
        self.clone_work()
        self.git(self.work, "branch", f"mine-{SESSION}")
        self.git(self.work, "branch", "fresh")
        self.git(self.work, "branch", "made-here")
        write(self.work / "second.txt")
        commit_all(self.work, self.git_environment)
        for name in ("shop", "start", "extra"):
            make_repository(self.root / name, self.git_environment)
        own, others = write(self.work / "own.txt"), write(self.work / "others.txt")
        by_worker, scratch = write(self.root / "shop" / "worker.txt"), write(self.temporary / "scratch.md")
        made, strange = write(self.temporary / "made.txt"), write(self.temporary / "strange.txt")
        now = time.time()
        entries = [{"time": now, "call": str(path), "tool": "write", "writes": str(path)} for path in (own, scratch, self.work / "gone.txt")]
        entries += [
            {"time": 1, "call": "old", "tool": "write", "writes": str(others)},
            {"time": now, "call": "run", "tool": "shell", "command": f"make-it --into {made.as_posix()}"},
            {"time": now, "call": "make", "tool": "shell", "command": "git branch made-here"},
        ]
        self.write_transcript(entries, [{"time": now, "call": "a", "tool": "write", "writes": str(by_worker)}], folder=str(self.root / "start"))
        out = self.run_state("--folder", str(self.root / "extra"))

        self.assertNotIn("Missing", out)
        repos = [line for line in out.splitlines() if line.startswith("Repo ")]
        self.assertEqual([Path(line[len("Repo ") :].split(": on branch")[0]).name for line in repos], ["work", "extra", "start", "shop"])
        self.assertIn("on branch main, 1 ahead of and 0 behind origin/main", repos[0])
        self.assertEqual(len(items_under(out, "Commits to push")), 1)
        self.assertEqual(items_under(out, "Uncommitted, this session's own"), [f"{own.as_posix()} (untracked)"])
        self.assertEqual(items_under(out, "Uncommitted, not known"), [f"{others.as_posix()} (untracked)"])
        self.assertEqual([item.split(":")[0] for item in items_under(out, "Offered for removal")], ["branch made-here"])
        self.assertEqual([item.split(":")[0] for item in items_under(out, "Needs a yes of its own to remove")], [f"branch mine-{SESSION}"])
        self.assertIn("branch fresh", [item.split(":")[0] for item in items_under(out, "Left alone")])
        self.assertIn("Files that the agent wrote, besides 1 that no longer exist:", out)
        self.assertEqual(set(items_under(out, "Files that the agent wrote")), {path.as_posix() for path in (own, scratch, by_worker)})
        changed = [item.split(" (")[0] for item in items_under(out, "Other changed files in")]
        self.assertIn(str(others), changed)
        self.assertNotIn(str(own), changed)
        for title, path in (("Leftovers, this session's own", scratch), ("Leftovers known only", made)):
            self.assertEqual([item.split(" (")[0] for item in items_under(out, title)], [path.as_posix()], title)
        self.assertEqual({item.split(" (")[0] for item in items_under(out, "Leftovers left alone")}, {path.as_posix() for path in (strange, others)})

    def test_only_with_the_flag_is_a_repo_fetched(self) -> None:
        origin = self.clone_work()
        self.git(self.work, "switch", "--quiet", "--create", "topic")
        self.git(self.work, "push", "--quiet", "--set-upstream", "origin", "topic")
        self.git(origin, "branch", "-D", "topic")
        self.write_transcript([])
        self.assertNotIn("is gone", self.run_state())
        self.assertIn("its remote branch origin/topic is gone", self.run_state("--fetch"))

    def test_without_a_part_one_line_names_it_and_the_rest_is_printed(self) -> None:
        self.clone_work()
        changed = write(self.work / "a.txt")
        leftover = write(self.temporary / "log.txt")
        broken_reader = write(self.root / "broken_reader.py", "raise RuntimeError('two\\nlines')")
        settings_file = self.wired / self.places.wired_module_file(kit.MODULE_KEY, kit.wrap_settings.SETTINGS_FILE_NAME)
        cases = {
            "nothing says where the session started": lambda: None,
            "no transcript reader": lambda: (self.write_transcript([]), self.write_settings(**{TRANSCRIPT_READER_KEY: ""})),
            "two lines": lambda: self.write_settings(**{TRANSCRIPT_READER_KEY: str(broken_reader)}),
            "session.jsonl": lambda: (self.write_settings(), (self.root / "transcripts" / "session.jsonl").unlink()),
            "the wrap's settings": lambda: settings_file.write_text("{broken", encoding="utf-8"),
        }
        for reason, break_part in cases.items():
            with self.subTest(reason=reason):
                break_part()
                out = self.run_state()
                (missing,) = [line for line in out.splitlines() if line.startswith("Missing: ")]
                self.assertIn(reason, missing)
                self.assertEqual(items_under(out, "Uncommitted, not known"), [f"{changed.as_posix()} (untracked)"])
                self.assertNotIn("Files that the agent wrote", out)
                self.assertEqual(len(items_under(out, "Other changed files in")), 2)
                self.assertTrue(items_under(out, "Leftovers left alone")[0].startswith(leftover.as_posix()))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
