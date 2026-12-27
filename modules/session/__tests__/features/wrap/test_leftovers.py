"""Tests of leftovers.py on made-up temporary folders: whose each file is, what is unused, and what is never offered. The files are made now, and a fresh one gets a time after the in-use time, which lies ahead of now. No file tells when it was made but one to which a test gives a time."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from baseline.features.modules.module_code import import_module_file
from lib.__tests__.links import make_link
from lib.transcripts.model import Command, FileRead, Thread, WrittenFile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]

leftovers = import_module_file(MODULE_FOLDER / "features" / "wrap" / "leftovers.py")

SESSION = "aaaa-1111"
OTHER_SESSION = "bbbb-2222"
GROUPS = ("own", "from_command", "unused", "left_alone")

# CORE - TESTS ---------------------------------------------------------------- #


class LeftoversTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.folder = self.root / "~tmp"
        self.folder.mkdir()
        self.system = self.root / "system"
        self.system.mkdir()
        self.now = float(int(time.time()))
        self.in_use_since = self.now + 10_000
        self.fresh = self.in_use_since + 1_000
        self.born: dict = {}
        self.real_birth_time = leftovers.birth_time
        patcher = mock.patch.object(leftovers, "birth_time", lambda path: self.born.get(Path(path).name))
        patcher.start()
        self.addCleanup(patcher.stop)

    def make(self, name: str, moment: float = None, base: Path = None) -> Path:
        """Make a file with its parent folders, last written now or at the given time."""
        path = (base or self.folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("made up", encoding="utf-8")
        if moment is not None:
            os.utime(path, (moment, moment))
        return path

    def traces(self, written=(), commands=(), started: float = 1.0):
        """Give the traces of a session whose main thread wrote files and whose worker ran commands."""
        main = Thread("main", written_files=[WrittenFile(str(path), "write", 1, moment) for path, moment in written])
        worker = Thread("worker", commands=[Command(text, "shell", 1, moment, background) for text, moment, background in commands])
        return leftovers.gather_traces([main, worker], SESSION, started)

    def sorted_names(self, traces, patterns=(), untracked=()) -> dict:
        """Find the leftovers, and give for each group that has any the names of its items from the test's root."""
        self.found = leftovers.find_leftovers(traces, self.folder, patterns, [str(path) for path in untracked], self.in_use_since, self.system)
        groups = {group: [os.path.relpath(item.path, self.root).replace(os.sep, "/") for item in getattr(self.found, group)] for group in GROUPS}
        return {group: names for group, names in groups.items() if names}

    def test_a_file_is_the_sessions_own_by_a_write_tool_or_by_the_identifier_in_its_name(self) -> None:
        written = self.make("nötes one.md", self.fresh)
        self.make(f"log-{SESSION}-1.txt", self.fresh)
        self.make(f"log-{SESSION}1.txt", self.fresh)
        self.make(f"log-{OTHER_SESSION}.txt", self.fresh)
        found = self.sorted_names(self.traces([(written, self.fresh)]))
        self.assertEqual(found["own"], [f"~tmp/log-{SESSION}-1.txt", "~tmp/nötes one.md"])
        self.assertEqual(found["left_alone"], [f"~tmp/log-{SESSION}1.txt", f"~tmp/log-{OTHER_SESSION}.txt"])

    def test_without_an_identifier_or_a_transcript_nothing_is_the_sessions_own(self) -> None:
        self.make("old.txt")
        self.make("fresh.txt", self.fresh)
        self.assertEqual(self.sorted_names(leftovers.gather_traces()), {"unused": ["~tmp/old.txt"], "left_alone": ["~tmp/fresh.txt"]})

    def test_a_write_or_a_command_before_the_sessions_start_proves_nothing(self) -> None:
        written, run = self.make("written.md", self.fresh), self.make("run.txt", self.fresh)
        traces = self.traces([(written, self.fresh)], [(f"make > {run}", self.fresh, False)], started=self.fresh + 1)
        self.assertEqual(self.sorted_names(traces), {"left_alone": ["~tmp/run.txt", "~tmp/written.md"]})

    def test_a_fresh_file_of_another_session_that_a_command_read_is_left_alone(self) -> None:
        for name in ("read-later.txt", "read-before.log", "read-long-before.log"):
            self.make(name, self.fresh)
        commands = [
            ("run.sh ~tmp/read-later.txt", self.fresh + 60, False),
            ("cd /work; tail -n 5 ~tmp/read-before.log 2>/dev/null | head -2", self.fresh - 60, False),
            ("sh ~tmp/read-long-before.log", self.fresh - leftovers.COMMAND_SECONDS - 60, False),
        ]
        self.assertEqual(self.sorted_names(self.traces(commands=commands)), {"left_alone": ["~tmp/read-before.log", "~tmp/read-later.txt", "~tmp/read-long-before.log"]})

    def test_a_file_written_while_a_command_that_names_it_could_run_is_known_only_from_the_command(self) -> None:
        for name in ("made.txt", "made.txt.bak", "copied out.txt", "server.log", "folder/a.txt", "folder/sub/b.txt", "elsewhere.txt"):
            self.make(name, self.fresh)
        commands = [
            ("make > '~tmp/made.txt' 2>&1", self.fresh - 60, False),
            ("cat x > ~tmp\\copied\\ out.txt", self.fresh, False),
            ("serve ~tmp/server.log", self.fresh - leftovers.COMMAND_SECONDS * 10, True),
            ("cd ~tmp/folder && python build.py", self.fresh - 60, False),
            ("make > other/elsewhere.txt", self.fresh, False),
        ]
        found = self.sorted_names(self.traces(commands=commands))
        self.assertEqual(found["from_command"], ["~tmp/copied out.txt", "~tmp/folder", "~tmp/made.txt", "~tmp/server.log"])
        self.assertEqual(found["left_alone"], ["~tmp/elsewhere.txt", "~tmp/made.txt.bak"])

    def test_a_folder_is_judged_by_the_newest_write_inside_it_at_any_depth(self) -> None:
        self.make("old/a.txt")
        self.make("busy/a.txt")
        self.make("busy/deep/er/b.txt", self.fresh)
        (self.folder / "empty").mkdir()
        self.assertEqual(self.sorted_names(self.traces()), {"unused": ["~tmp/empty", "~tmp/old"], "left_alone": ["~tmp/busy"]})
        self.assertEqual(self.found.left_alone[0].modified, self.fresh)
        self.assertTrue(self.found.left_alone[0].is_folder)

    def test_a_folder_of_the_session_is_one_item_and_a_mixed_one_is_split(self) -> None:
        written = [self.make("mine/a.txt", self.fresh), self.make("mine/b.txt", self.fresh), self.make("mixed/c.txt", self.fresh)]
        self.make("mixed/live.txt", self.fresh)
        self.make("mixed/sub/old.txt")
        found = self.sorted_names(self.traces([(path, self.fresh) for path in written]))
        self.assertEqual(found, {"own": ["~tmp/mine", "~tmp/mixed/c.txt"], "unused": ["~tmp/mixed/sub"], "left_alone": ["~tmp/mixed/live.txt"]})

    def test_a_write_to_an_own_file_that_the_session_does_not_account_for_is_shown(self) -> None:
        paths = [self.make(name, self.fresh) for name in ("a.txt", "b.txt", "c.txt")]
        long_before = self.fresh - leftovers.COMMAND_SECONDS - 60
        traces = self.traces([(paths[0], long_before), (paths[1], long_before), (paths[2], self.fresh)], [("sed -i s/x/y/ ~tmp/b.txt", self.fresh, False)])
        self.sorted_names(traces)
        self.assertEqual([item.is_changed_later for item in self.found.own], [True, False, False])

    def test_a_file_that_was_there_before_the_sessions_first_write_is_shown(self) -> None:
        tools = {"edited.md": "Edit", "read.md": "Write", "old.md": "Write", "read-later.md": "Write", "replaced.md": "Edit", "unknown.md": "Write", "written.md": "Write"}
        paths = {name: self.make(name, self.fresh) for name in tools}
        self.born = {"old.md": self.fresh - 60, "replaced.md": self.fresh, "written.md": self.fresh}
        writes = [WrittenFile(str(path), tools[name], 1, self.fresh) for name, path in paths.items()]
        writes.append(WrittenFile(str(paths["written.md"]), "Edit", 1, self.fresh + 1))
        reads = [FileRead(str(paths["read.md"]), 1, self.fresh - 1), FileRead(str(paths["read-later.md"]), 1, self.fresh + 1)]
        self.sorted_names(leftovers.gather_traces([Thread("main", written_files=writes), Thread("worker", file_reads=reads)], SESSION, 1.0))
        self.assertEqual({Path(item.path).name for item in self.found.own if item.is_older}, {"edited.md", "old.md", "read.md", "replaced.md"})
        self.assertEqual(len(self.found.own), len(tools))

    def test_the_time_a_file_was_made_is_the_systems_own_or_none(self) -> None:
        path = self.make("a.txt", self.fresh)
        born = self.real_birth_time(path)
        self.assertTrue(born is None or born < self.in_use_since)
        self.assertIsNone(self.real_birth_time(self.folder / "missing"))

    def test_a_link_a_repo_and_what_cannot_be_read_whole_are_never_offered(self) -> None:
        target = self.make("precious/a.txt", base=self.root).parent
        make_link(target, self.folder / "link")
        self.make("holder/clone/.git/HEAD")
        for name in ("HEAD", "objects/x", "refs/x"):
            self.make(f"bare/{name}")
        self.make("large/a.txt")
        self.make("large/b.txt")
        with mock.patch.object(leftovers, "MOST_ENTRIES", 1):
            self.assertEqual(self.sorted_names(self.traces()), {"left_alone": [f"~tmp/{name}" for name in ("bare", "holder", "large", "link")]})
        self.assertEqual([item.reason for item in self.found.left_alone], [leftovers.HOLDS_REPO, leftovers.HOLDS_REPO, leftovers.TOO_MANY, leftovers.IS_LINK])
        with mock.patch.object(leftovers.os, "listdir", side_effect=[["large"], PermissionError()]):
            self.assertEqual(self.sorted_names(self.traces()), {"left_alone": ["~tmp/large"]})

    def test_a_link_in_an_unused_folder_is_not_followed(self) -> None:
        target = self.make("precious/a.txt", self.fresh, self.root).parent
        self.make("old/a.txt")
        make_link(target, self.folder / "old" / "link")
        self.assertEqual(self.sorted_names(self.traces()), {"unused": ["~tmp/old"]})

    def test_the_patterns_choose_what_is_looked_at_in_the_systems_temporary_folder(self) -> None:
        for name, moment in ((f"quiet-{SESSION}-x", self.fresh), (f"quiet-{OTHER_SESSION}-x", self.fresh), ("quiet-old", None), ("precious", None)):
            self.make(name, moment, self.system)
        found = self.sorted_names(self.traces(), ["quiet-*"])
        self.assertEqual(found, {"own": [f"system/quiet-{SESSION}-x"], "unused": ["system/quiet-old"], "left_alone": [f"system/quiet-{OTHER_SESSION}-x"]})
        self.assertEqual(self.sorted_names(self.traces()), {})

    def test_a_pattern_never_takes_the_folder_that_the_temporary_folder_is_in(self) -> None:
        self.make("notes.md")
        self.system = self.root
        self.assertEqual(self.sorted_names(self.traces(), ["~*"]), {"unused": ["~tmp/notes.md"]})

    def test_untracked_files_beside_one_of_the_session_are_sorted_and_the_sessions_own_work_is_left_out(self) -> None:
        repo = self.root / "repo"
        written, old, fresh = self.make("src/new.py", self.fresh, repo), self.make("src/dump.log", None, repo), self.make("src/other.py", self.fresh, repo)
        far = self.make("docs/far.md", None, repo)
        found = self.sorted_names(self.traces([(written, self.fresh)]), untracked=[written, old, fresh, far])
        self.assertEqual(found, {"unused": ["repo/src/dump.log"], "left_alone": ["repo/src/other.py"]})
        self.assertEqual({item.place for item in (*self.found.unused, *self.found.left_alone)}, {leftovers.REPO_PLACE})

    def test_an_untracked_file_in_the_temporary_folder_is_one_item(self) -> None:
        written, old = self.make("a.txt", self.fresh), self.make("b.txt")
        found = self.sorted_names(self.traces([(written, self.fresh)]), untracked=[written, old])
        self.assertEqual(found, {"own": ["~tmp/a.txt"], "unused": ["~tmp/b.txt"]})

    def test_a_missing_temporary_folder_has_no_leftovers(self) -> None:
        self.folder.rmdir()
        self.assertEqual(self.sorted_names(self.traces()), {})


if __name__ == "__main__":
    unittest.main()
