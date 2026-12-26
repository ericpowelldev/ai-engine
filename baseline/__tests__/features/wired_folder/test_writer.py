"""Tests of the writer: its protections, its log, and the measuring of loads."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from baseline.file_names import WIRING_LOG_PATH
from baseline.features.issues.issues import Issues
from baseline.features.wired_folder.log import fingerprint, read_log
from baseline.features.wired_folder.mark import mark_text
from baseline.features.wired_folder.target import OutsideWiredFolderError
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, PART_BODY, PART_DESCRIPTION, Load, Writer
from lib.__tests__.links import make_link
from lib.files.files import write_whole

# CORE - WRITER TESTS ---------------------------------------------------------------- #


class WriterTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name) / "wired"
        self.folder.mkdir()

    def run_once(self, files: dict, dry_run: bool = False, issues: Issues = None) -> Writer:
        """Write the files through one connector and return the writer."""
        writer = Writer(self.folder, dry_run=dry_run, brand="b", profile="p", project_profile="q")
        bound = writer.for_connector("mod", "conn")
        for path, content in files.items():
            bound.write(path, content)
        writer.finish(issues)
        return writer

    def test_the_mark_and_a_second_write_name_the_module_by_its_text(self) -> None:
        writer = Writer(self.folder, module_texts={"kitchen": "/k/kitchen (Kitchen)", "shop": "/s/shop"})
        writer.for_connector("kitchen", "first").write("notes.md", "one\n")
        writer.for_connector("shop", "second").write("notes.md", "two\n")
        issues = Issues()
        writer.finish(issues)
        self.assertTrue((self.folder / "notes.md").read_text().startswith(mark_text("notes.md", "/s/shop", "second")))
        messages = [issue.message for issue in issues]
        self.assertEqual(len(messages), 1)
        self.assertIn("/k/kitchen (Kitchen)", messages[0])
        self.assertIn("/s/shop", messages[0])

    def test_writes_a_file_and_logs_it(self) -> None:
        self.run_once({"a/one.txt": "hello\n"})
        self.assertEqual((self.folder / "a" / "one.txt").read_text(), "hello\n")
        log = read_log(self.folder / WIRING_LOG_PATH)
        written = (self.folder / "a" / "one.txt").read_bytes()
        self.assertEqual(log.files, [{"path": "a/one.txt", "module": "mod", "connector": "conn", "sha256": fingerprint(written)}])

    def test_the_log_names_the_brand_the_profile_and_the_project_profile(self) -> None:
        self.run_once({"one.txt": "x"})
        log = read_log(self.folder / WIRING_LOG_PATH)
        self.assertEqual((log.brand, log.profile, log.project_profile), ("b", "p", "q"))

    def test_a_run_without_a_project_profile_logs_none_for_it(self) -> None:
        Writer(self.folder, brand="b", profile="p").finish()
        log = read_log(self.folder / WIRING_LOG_PATH)
        self.assertIsNone(log.project_profile)
        self.assertIsNone(json.loads((self.folder / WIRING_LOG_PATH).read_text())["project_profile"])

    def test_an_unchanged_file_is_not_written_again(self) -> None:
        self.run_once({"one.txt": "x"})
        target = self.folder / "one.txt"
        before = target.stat().st_mtime_ns
        writer = self.run_once({"one.txt": "x"})
        self.assertEqual(writer.changes, [])
        self.assertEqual(target.stat().st_mtime_ns, before)

    def test_a_changed_file_is_an_update(self) -> None:
        self.run_once({"one.txt": "x"})
        writer = self.run_once({"one.txt": "y"})
        self.assertEqual([(c.action, c.path) for c in writer.changes], [("update", "one.txt")])

    def test_no_temporary_file_is_left(self) -> None:
        self.run_once({"d/one.txt": "x"})
        names = sorted(p.relative_to(self.folder).as_posix() for p in self.folder.rglob("*") if p.is_file())
        self.assertEqual(names, sorted([WIRING_LOG_PATH, "d/one.txt"]))

    def test_a_path_outside_the_wired_folder_is_refused(self) -> None:
        writer = Writer(self.folder)
        for path in ("../escape.txt", "/tmp/escape.txt", "a/../../escape.txt", ".", WIRING_LOG_PATH):
            with self.assertRaises(OutsideWiredFolderError):
                writer.write(path, "x", "mod", "conn")
        self.assertFalse((self.folder.parent / "escape.txt").exists())

    def test_a_link_that_leads_outside_is_refused(self) -> None:
        outside = Path(self._temporary.name) / "outside"
        outside.mkdir()
        make_link(outside, self.folder / "link")
        with self.assertRaises(OutsideWiredFolderError):
            Writer(self.folder).write("link/file.txt", "x", "mod", "conn")

    def test_dry_run_reports_and_writes_nothing(self) -> None:
        self.run_once({"keep.txt": "k"})
        before = sorted(str(p) for p in self.folder.rglob("*"))
        log_before = (self.folder / WIRING_LOG_PATH).read_text()
        writer = self.run_once({"new.txt": "n", "keep.txt": "changed"}, dry_run=True)
        actions = sorted((c.action, c.path) for c in writer.changes)
        self.assertEqual(actions, [("create", "new.txt"), ("update", "keep.txt")])
        self.assertEqual(sorted(str(p) for p in self.folder.rglob("*")), before)
        self.assertEqual((self.folder / WIRING_LOG_PATH).read_text(), log_before)
        self.assertEqual((self.folder / "keep.txt").read_text(), "k")

    def test_a_connector_writer_tells_its_wired_folder_and_whether_the_run_is_dry(self) -> None:
        for dry_run in (False, True):
            bound = Writer(self.folder, dry_run=dry_run).for_connector("mod", "conn")
            self.assertEqual((self.folder.resolve(), dry_run), (bound.wired_folder, bound.dry_run))

    def test_a_connector_writer_gives_a_copy_of_the_previous_log_or_none(self) -> None:
        self.assertIsNone(Writer(self.folder).for_connector("mod", "conn").previous_log)
        self.run_once({"one.txt": "x"})
        writer = Writer(self.folder)
        previous = writer.for_connector("mod", "conn").previous_log
        self.assertEqual(previous.file_paths(), ["one.txt"])
        previous.files.clear()
        self.assertEqual(writer.previous_log.file_paths(), ["one.txt"])

    def test_dry_run_reports_the_removal_of_a_stale_file(self) -> None:
        self.run_once({"old.txt": "o", "keep.txt": "k"})
        writer = self.run_once({"keep.txt": "k"}, dry_run=True)
        self.assertEqual([(c.action, c.path) for c in writer.changes], [("remove", "old.txt")])
        self.assertTrue((self.folder / "old.txt").exists())

    def test_a_file_the_run_stops_writing_is_removed_with_its_empty_folder(self) -> None:
        self.run_once({"d/deep/old.txt": "o", "keep.txt": "k"})
        writer = self.run_once({"keep.txt": "k"})
        self.assertEqual([(c.action, c.path) for c in writer.changes], [("remove", "d/deep/old.txt")])
        self.assertFalse((self.folder / "d").exists())
        self.assertTrue((self.folder / "keep.txt").exists())

    def test_a_file_that_was_never_logged_is_left_alone(self) -> None:
        (self.folder / "mine.txt").write_text("mine")
        self.run_once({"one.txt": "x"})
        self.run_once({})
        self.assertTrue((self.folder / "mine.txt").exists())
        self.assertFalse((self.folder / "one.txt").exists())

    def test_the_log_holds_the_issues(self) -> None:
        issues = Issues()
        issues.add("src", "something")
        writer = Writer(self.folder)
        writer.finish(issues)
        data = json.loads((self.folder / WIRING_LOG_PATH).read_text())
        self.assertEqual(data["issues"], [{"source": "src", "message": "something"}])

    def test_the_log_is_not_a_wired_file(self) -> None:
        self.run_once({"one.txt": "x"})
        self.assertNotIn(WIRING_LOG_PATH, read_log(self.folder / WIRING_LOG_PATH).file_paths())


class WriterKeepsAndLogsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.folder = self.root / "wired"
        self.folder.mkdir()

    def test_a_file_replaced_by_a_later_connector_is_written_once_by_the_last_one(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod", "first").write("one.md", "first\n")
        writer.for_connector("mod", "second").write("one.md", "second\n")
        changes = writer.finish()
        self.assertEqual([(c.action, c.path) for c in changes], [("create", "one.md")])
        self.assertIn("second", (self.folder / "one.md").read_text())
        self.assertNotIn("first", (self.folder / "one.md").read_text())
        entry = {"path": "one.md", "module": "mod", "connector": "second", "sha256": fingerprint((self.folder / "one.md").read_bytes())}
        self.assertEqual(read_log(self.folder / WIRING_LOG_PATH).files, [entry])

    def test_a_path_written_by_two_connectors_is_a_wiring_issue_naming_both(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod-a", "first").write("one.md", "first\n")
        writer.for_connector("mod-b", "second").write("one.md", "second\n")
        issues = Issues()
        writer.finish(issues)
        messages = [issue.message for issue in issues]
        self.assertEqual(len(messages), 1)
        for expected in ("one.md", "mod-a", "first", "mod-b", "second"):
            self.assertIn(expected, messages[0])
        self.assertIn("second", (self.folder / "one.md").read_text())

    def test_a_connector_that_writes_a_path_twice_is_no_issue(self) -> None:
        writer = Writer(self.folder)
        bound = writer.for_connector("mod", "conn")
        bound.write("one.md", "first\n")
        bound.write("one.md", "second\n")
        issues = Issues()
        writer.finish(issues)
        self.assertEqual(len(issues), 0)

    def test_a_replacement_that_returns_to_the_disk_content_writes_nothing(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("one.txt", "same")
        first.finish()
        target = self.folder / "one.txt"
        before = target.stat().st_mtime_ns
        writer = Writer(self.folder)
        writer.for_connector("mod", "a").write("one.txt", "other")
        writer.for_connector("mod", "b").write("one.txt", "same")
        self.assertEqual(writer.finish(), [])
        self.assertEqual(target.stat().st_mtime_ns, before)

    def test_write_tells_whether_the_content_differs_from_the_disk(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("one.txt", "same")
        first.finish()
        bound = Writer(self.folder).for_connector("mod", "conn")
        self.assertFalse(bound.write("one.txt", "same"))
        self.assertTrue(bound.write("one.txt", "other"))
        self.assertTrue(bound.write("new.txt", "x"))

    def test_a_dry_run_reports_each_path_once(self) -> None:
        writer = Writer(self.folder, dry_run=True)
        writer.for_connector("mod", "a").write("one.txt", "1")
        writer.for_connector("mod", "b").write("one.txt", "2")
        self.assertEqual([(c.action, c.path) for c in writer.finish()], [("create", "one.txt")])
        self.assertFalse((self.folder / "one.txt").exists())

    def test_an_interrupted_run_leaves_no_file_that_no_log_lists(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("old.txt", "o")
        first.finish()
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("new.txt", "n")
        real = write_whole
        calls = []

        def interrupt_after_the_log(target, content):
            """Record each write, and interrupt every write after the first."""
            calls.append(target)
            if len(calls) > 1:
                raise KeyboardInterrupt()
            real(target, content)

        with mock.patch("baseline.features.wired_folder.writer.write_whole", interrupt_after_the_log):
            with self.assertRaises(KeyboardInterrupt):
                writer.finish()
        self.assertEqual(sorted(read_log(self.folder / WIRING_LOG_PATH).file_paths()), ["new.txt", "old.txt"])
        self.assertTrue((self.folder / "old.txt").exists())

    def test_an_os_error_is_a_wiring_issue_and_the_run_goes_on(self) -> None:
        (self.folder / "blocked").mkdir()
        (self.folder / "blocked" / "inner.txt").write_text("x")
        issues = Issues()
        writer = Writer(self.folder)
        bound = writer.for_connector("mod", "conn")
        bound.write("blocked", "x")
        bound.write("fine.txt", "y")
        changes = writer.finish(issues)
        self.assertEqual([c.path for c in changes], ["fine.txt"])
        self.assertEqual(len(issues), 1)
        self.assertTrue((self.folder / WIRING_LOG_PATH).exists())

    def test_a_write_replaces_a_link_with_a_real_file_and_leaves_its_target(self) -> None:
        victim = self.root / "victim.txt"
        victim.write_text("keep")
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("link.txt", "x")
        first.finish()
        (self.folder / "link.txt").unlink()
        make_link(victim, self.folder / "link.txt")
        writer = Writer(self.folder)
        self.assertTrue(writer.for_connector("mod", "conn").write("link.txt", "keep"))
        self.assertEqual([(c.action, c.path) for c in writer.finish()], [("update", "link.txt")])
        self.assertFalse((self.folder / "link.txt").is_symlink())
        self.assertEqual(victim.read_text(), "keep")

    def test_removing_a_stale_link_unlinks_the_link_and_not_its_target(self) -> None:
        victim = self.root / "victim.txt"
        victim.write_text("keep")
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("link.txt", "x")
        first.finish()
        (self.folder / "link.txt").unlink()
        make_link(victim, self.folder / "link.txt")
        Writer(self.folder).finish()
        self.assertFalse((self.folder / "link.txt").is_symlink())
        self.assertEqual(victim.read_text(), "keep")

    def test_a_stale_path_that_now_leads_outside_is_left_alone_with_an_issue(self) -> None:
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "one.txt").write_text("keep")
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("sub/one.txt", "x")
        first.finish()
        (self.folder / "sub" / "one.txt").unlink()
        (self.folder / "sub").rmdir()
        make_link(outside, self.folder / "sub")
        issues = Issues()
        Writer(self.folder).finish(issues)
        self.assertEqual((outside / "one.txt").read_text(), "keep")
        self.assertEqual(len(issues), 1)
        self.assertIn("sub/one.txt", next(iter(issues)).message)

    def test_a_name_that_is_a_parent_marker_is_refused(self) -> None:
        for path in ("a/..", "..", ""):
            with self.assertRaises(OutsideWiredFolderError):
                Writer(self.folder).resolve(path)

    def test_a_stale_path_that_is_the_same_file_as_a_written_one_stays(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("old.txt", "x")
        first.finish()
        os.link(self.folder / "old.txt", self.folder / "new.txt")
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("new.txt", "x")
        writer.finish()
        self.assertTrue((self.folder / "old.txt").exists())

    def test_a_connector_that_cannot_wire_keeps_its_earlier_files(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "kept").write("kept.txt", "k")
        first.for_connector("mod", "other").write("other.txt", "o")
        first.finish()
        writer = Writer(self.folder)
        writer.for_connector("mod", "other").write("other.txt", "o")
        writer.carry_forward("mod", "kept")
        writer.finish()
        log = read_log(self.folder / WIRING_LOG_PATH)
        self.assertEqual(sorted(log.file_paths()), ["kept.txt", "other.txt"])
        self.assertTrue((self.folder / "kept.txt").exists())

    def test_a_module_that_cannot_load_keeps_its_earlier_files(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("kept.txt", "k")
        first.finish()
        writer = Writer(self.folder)
        writer.carry_forward("mod")
        writer.finish()
        self.assertEqual(read_log(self.folder / WIRING_LOG_PATH).file_paths(), ["kept.txt"])
        self.assertTrue((self.folder / "kept.txt").exists())


class WriterUsersFilesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.folder = self.root / "wired"
        self.folder.mkdir()

    def wire(self, files: dict, issues: Issues) -> list:
        """Write files in a new writer and give its changes."""
        writer = Writer(self.folder)
        for path, content in files.items():
            writer.for_connector("mod", "conn").write(path, content)
        return writer.finish(issues)

    def test_a_file_the_log_does_not_list_and_without_the_mark_survives_with_an_issue(self) -> None:
        for name in ("NOTES.md", ".gitignore", "notes/own/NOTE.md"):
            (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_text("mine\n")
        issues = Issues()
        changes = self.wire({"NOTES.md": "engine\n", ".gitignore": "*\n", "notes/own/NOTE.md": "engine\n", "other.md": "o\n"}, issues)
        self.assertEqual([c.path for c in changes], ["other.md"])
        for name in ("NOTES.md", ".gitignore", "notes/own/NOTE.md"):
            self.assertEqual((self.folder / name).read_text(), "mine\n")
        self.assertEqual(read_log(self.folder / WIRING_LOG_PATH).file_paths(), ["other.md"])
        messages = [issue.message for issue in issues]
        self.assertEqual(len(messages), 3)
        self.assertTrue(all("belongs to the architect" in message for message in messages))
        self.assertIn("NOTES.md", messages[0])

    def test_a_file_that_carries_the_mark_counts_as_the_engines_when_the_log_is_lost(self) -> None:
        for name, opening in (("one.md", ""), ("two.md", "---\nk: v\n---\n"), ("three.sh", "#!/bin/sh\n")):
            with self.subTest(name=name):
                self.wire({name: opening + "first\n"}, Issues())
                (self.folder / WIRING_LOG_PATH).unlink()
                issues = Issues()
                self.assertEqual([(c.action, c.path) for c in self.wire({name: opening + "second\n"}, issues)], [("update", name)])
                self.assertEqual(len(issues), 0)
                self.assertIn("second", (self.folder / name).read_text())

    def test_a_user_link_is_left_as_it_is(self) -> None:
        victim = self.root / "victim.txt"
        victim.write_text("keep")
        make_link(victim, self.folder / "link.txt")
        issues = Issues()
        self.assertEqual(self.wire({"link.txt": "x"}, issues), [])
        self.assertTrue((self.folder / "link.txt").is_symlink())
        self.assertEqual(len(issues), 1)

    def test_a_user_file_is_no_load(self) -> None:
        (self.folder / "mine.md").write_text("mine\n")
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("mine.md", "engine\n", Load("notes", PART_BODY))
        self.assertEqual(writer.measured_loads(), [])


class WriterLoadsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name) / "wired"
        self.folder.mkdir()

    def test_a_write_with_a_load_is_measured_by_the_text_written(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("one.md", "hello\n", Load("notes", PART_BODY))
        (load,) = writer.measured_loads()
        self.assertEqual((load.path, load.module, load.content_type, load.part), ("one.md", "mod", "notes", PART_BODY))
        writer.finish()
        self.assertEqual(load.size, len((self.folder / "one.md").read_text()))
        self.assertGreater(load.size, len("hello\n"))

    def test_a_write_without_a_load_is_not_measured(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("one.json", "{}")
        self.assertEqual(writer.measured_loads(), [])

    def test_the_list_follows_the_kept_writes_in_path_order(self) -> None:
        writer = Writer(self.folder)
        bound = writer.for_connector("mod", "conn")
        bound.write("b.md", "b", Load("rules", PART_ALWAYS_ON))
        bound.write("a.md", "aaaa", Load("notes", PART_DESCRIPTION))
        self.assertEqual([load.path for load in writer.measured_loads()], ["a.md", "b.md"])

    def test_a_later_write_of_a_path_replaces_its_load(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod", "a").write("one.txt", "x", Load("notes", PART_BODY))
        writer.for_connector("mod", "b").write("one.txt", "y")
        self.assertEqual(writer.measured_loads(), [])

    def test_a_load_is_measured_in_a_dry_run_and_when_the_file_is_unchanged(self) -> None:
        first = Writer(self.folder)
        first.for_connector("mod", "conn").write("one.txt", "x", Load("notes", PART_BODY))
        first.finish()
        for dry_run in (False, True):
            writer = Writer(self.folder, dry_run=dry_run)
            writer.for_connector("mod", "conn").write("one.txt", "x", Load("notes", PART_BODY))
            writer.finish()
            self.assertEqual(len(writer.measured_loads()), 1)

    def test_a_kind_that_is_not_a_load_kind_is_refused_and_nothing_is_kept(self) -> None:
        writer = Writer(self.folder)
        with self.assertRaises(ValueError):
            writer.for_connector("mod", "conn").write("one.txt", "x", Load("notes", "other"))
        self.assertEqual(writer.log.file_paths(), [])


class MeasuredPartsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name) / "wired"
        self.folder.mkdir()
        self.writer = Writer(self.folder)
        self.bound = self.writer.for_connector("writing-module", "conn")

    def test_a_description_and_a_body_are_measured_apart_by_their_texts(self) -> None:
        description, body = "Close the till.", "Count the till and report the difference."
        self.bound.write("close-till.md", f"{description}\n\n{body}\n", [Load("skills", PART_DESCRIPTION, "shop", description), Load("skills", PART_BODY, "shop", body)])
        loads = self.writer.measured_loads()
        self.assertEqual([(load.part, load.size) for load in loads], [(PART_DESCRIPTION, len(description)), (PART_BODY, len(body))])
        self.assertEqual({(load.path, load.module, load.content_type) for load in loads}, {("close-till.md", "shop", "skills")})

    def test_each_always_on_piece_counts_to_the_module_that_handed_it(self) -> None:
        pieces = [Load("rules", PART_ALWAYS_ON, "first", "one rule"), Load("glossary", PART_ALWAYS_ON, "second", size=7)]
        self.bound.write("ALWAYS.txt", "one rule\nseven c\n", pieces)
        loads = self.writer.measured_loads()
        self.assertEqual([(load.module, load.content_type, load.size) for load in loads], [("first", "rules", len("one rule")), ("second", "glossary", 7)])

    def test_a_load_carries_the_name_of_the_item_it_measures_or_none(self) -> None:
        self.bound.write("a.md", "ab", [Load("skills", PART_BODY, text="a", name="close-till"), Load("skills", PART_DESCRIPTION, size=1)])
        self.assertEqual([load.name for load in self.writer.measured_loads()], ["close-till", ""])

    def test_a_load_carries_its_kind_and_its_added_characters_or_neither(self) -> None:
        self.bound.write("a.md", "ab", [Load("notes", PART_BODY, text="a", kind="step", added_chars=4), Load("notes", PART_BODY, size=1)])
        self.assertEqual([(load.kind, load.added_chars, load.size) for load in self.writer.measured_loads()], [("step", 4, 1), ("", 0, 1)])

    def test_a_load_without_a_module_counts_to_the_writing_module(self) -> None:
        self.bound.write("a.md", "ab", [Load("notes", PART_BODY, text="a"), Load("notes", PART_DESCRIPTION, size=1)])
        self.assertEqual({load.module for load in self.writer.measured_loads()}, {"writing-module"})

    def test_a_single_load_without_text_or_size_measures_the_whole_written_text(self) -> None:
        self.bound.write("a.md", "hello\n", Load("notes", PART_BODY, "shop"))
        self.bound.write("b.md", "hello\n", [Load("notes", PART_BODY)])
        self.writer.finish()
        self.assertEqual([load.size for load in self.writer.measured_loads()], [len((self.folder / name).read_text()) for name in ("a.md", "b.md")])
        self.assertEqual(self.writer.measured_loads()[0].module, "shop")

    def test_the_entries_follow_the_path_order_then_the_stated_order(self) -> None:
        self.bound.write("b.md", "x", [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION, size=2)])
        self.bound.write("a.md", "y", [Load("notes", PART_DESCRIPTION, size=3), Load("notes", PART_BODY, size=4)])
        self.assertEqual([(load.path, load.size) for load in self.writer.measured_loads()], [("a.md", 3), ("a.md", 4), ("b.md", 1), ("b.md", 2)])

    def test_an_empty_list_of_loads_is_no_load(self) -> None:
        self.bound.write("a.md", "x", [])
        self.assertEqual(self.writer.measured_loads(), [])

    def test_a_later_write_replaces_every_load_of_its_path(self) -> None:
        self.bound.write("a.md", "x", [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION, size=1)])
        self.bound.write("a.md", "y", Load("notes", PART_BODY, size=5))
        self.assertEqual([load.size for load in self.writer.measured_loads()], [5])

    def test_a_wrong_load_is_refused_and_nothing_is_kept(self) -> None:
        cases = {
            "a part that is no part": [Load("notes", "other", size=1)],
            "both a text and a size": Load("notes", PART_BODY, text="a", size=1),
            "a negative size": Load("notes", PART_BODY, size=-1),
            "a size that is no number": Load("notes", PART_BODY, size="3"),
            "a negative number of added characters": Load("notes", PART_BODY, added_chars=-1),
            "a size that is true or false": Load("notes", PART_BODY, size=True),
            "an item that is no load": [Load("notes", PART_BODY, size=1), ("notes", PART_BODY)],
            "several loads where one measures the whole text": [Load("notes", PART_BODY, size=1), Load("notes", PART_DESCRIPTION)],
        }
        for label, loads in cases.items():
            with self.subTest(label):
                with self.assertRaises(ValueError):
                    self.bound.write("a.md", "x", loads)
                self.assertEqual(self.writer.log.file_paths(), [])


if __name__ == "__main__":
    unittest.main()
