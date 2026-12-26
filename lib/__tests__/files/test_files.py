"""Tests of the file operations: whole writes, JSON objects, the comparison with the disk, and empty folders."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import stat
import tempfile
import threading
import unittest
from pathlib import Path

from lib.__tests__.links import make_link
from lib.files.files import (
    NotAnObjectError,
    differs_from_disk,
    json_object_of,
    read_json_object,
    read_json_object_or_problem,
    remove_empty_parents,
    remove_folder,
    render_json_object,
    temporary_folder,
    write_whole,
)

# CORE - FILES TESTS ---------------------------------------------------------------- #


class TemporaryFolderTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.folder = Path(self._temp.name).resolve()


class WriteWholeTest(TemporaryFolderTest):
    def test_writes_in_a_new_folder_and_leaves_no_temporary_file(self) -> None:
        target = self.folder / "deeper" / "file.txt"
        write_whole(target, "text\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "text\n")
        self.assertEqual([item.name for item in target.parent.iterdir()], ["file.txt"])

    def test_keeps_line_endings_and_replaces_an_old_text(self) -> None:
        target = self.folder / "file.txt"
        write_whole(target, "old")
        write_whole(target, "a\r\nb\n")
        self.assertEqual(target.read_bytes(), b"a\r\nb\n")

    def test_replaces_a_link_and_leaves_its_target_alone(self) -> None:
        real = self.folder / "real.txt"
        real.write_text("kept", encoding="utf-8")
        link = self.folder / "link.txt"
        make_link(real, link)
        write_whole(link, "new")
        self.assertFalse(link.is_symlink())
        self.assertEqual(link.read_text(encoding="utf-8"), "new")
        self.assertEqual(real.read_text(encoding="utf-8"), "kept")

    def test_a_failed_write_leaves_no_temporary_file(self) -> None:
        target = self.folder / "file.txt"
        with self.assertRaises(UnicodeEncodeError):
            write_whole(target, "\ud800")
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_link_is_written_through_to_its_file_when_asked(self) -> None:
        real = self.folder / "real.txt"
        real.write_text("old", encoding="utf-8")
        link = self.folder / "link.txt"
        make_link(real, link)
        write_whole(link, "new", follow_link=True)
        self.assertTrue(link.is_symlink())
        self.assertEqual(real.read_text(encoding="utf-8"), "new")

    def test_the_mode_of_the_replaced_file_is_kept_only_when_asked(self) -> None:
        target = self.folder / "file.txt"
        target.write_text("old", encoding="utf-8")
        target.chmod(0o640)
        write_whole(target, "kept", keep_mode=True)
        # Windows keeps no file modes, so only the writes are proven there
        if os.name != "nt":
            self.assertEqual(target.stat().st_mode & 0o777, 0o640)
        write_whole(target, "default")
        if os.name != "nt":
            self.assertNotEqual(target.stat().st_mode & 0o777, 0o640)

    def test_keep_mode_on_a_new_file_writes_it(self) -> None:
        target = self.folder / "file.txt"
        write_whole(target, "new", keep_mode=True)
        self.assertEqual(target.read_text(encoding="utf-8"), "new")

    def test_stray_bytes_go_back_as_they_were_read_when_asked(self) -> None:
        target = self.folder / "file.txt"
        raw = b"a\xffb\n"
        write_whole(target, raw.decode("utf-8", "surrogateescape"), keep_stray_bytes=True)
        self.assertEqual(target.read_bytes(), raw)
        with self.assertRaises(UnicodeEncodeError):
            write_whole(target, raw.decode("utf-8", "surrogateescape"))
        self.assertEqual(target.read_bytes(), raw)
        self.assertEqual([item.name for item in self.folder.iterdir()], ["file.txt"])


class OpenElsewhereTest(TemporaryFolderTest):
    def open_for_a_moment(self, file: Path) -> None:
        """Write a file and hold it open until a moment has passed."""
        file.write_text("old", encoding="utf-8")
        reader = open(file, encoding="utf-8")
        self.addCleanup(reader.close)
        timer = threading.Timer(0.1, reader.close)
        self.addCleanup(timer.join)
        timer.start()

    def test_a_file_that_a_reader_closes_soon_is_replaced(self) -> None:
        target = self.folder / "order.txt"
        self.open_for_a_moment(target)
        write_whole(target, "new")
        self.assertEqual(target.read_text(encoding="utf-8"), "new")

    def test_a_folder_with_a_file_that_a_reader_closes_soon_is_removed(self) -> None:
        folder = self.folder / "orders"
        folder.mkdir()
        self.open_for_a_moment(folder / "order.txt")
        remove_folder(folder)
        self.assertFalse(folder.exists())


class RemoveFolderTest(TemporaryFolderTest):
    def test_a_folder_with_a_read_only_file_is_removed(self) -> None:
        folder = self.folder / "old"
        (folder / "inner").mkdir(parents=True)
        (folder / "inner" / "kept.txt").write_text("x", encoding="utf-8")
        os.chmod(folder / "inner" / "kept.txt", stat.S_IREAD)
        remove_folder(folder)
        self.assertFalse(folder.exists())

    def test_a_missing_folder_raises_unless_errors_are_ignored(self) -> None:
        remove_folder(self.folder / "none", ignore_errors=True)
        with self.assertRaises(FileNotFoundError):
            remove_folder(self.folder / "none")

    def test_a_temporary_folder_is_gone_after_its_use(self) -> None:
        with temporary_folder("shelf-") as folder:
            (folder / "a.txt").write_text("x", encoding="utf-8")
        self.assertFalse(folder.exists())


class DiffersFromDiskTest(TemporaryFolderTest):
    def test_a_missing_file_differs(self) -> None:
        self.assertTrue(differs_from_disk(self.folder / "absent", "x"))

    def test_the_same_text_does_not_differ_and_another_does(self) -> None:
        target = self.folder / "file.txt"
        write_whole(target, "same")
        self.assertFalse(differs_from_disk(target, "same"))
        self.assertTrue(differs_from_disk(target, "other"))

    def test_a_link_differs_even_with_the_same_text(self) -> None:
        real = self.folder / "real.txt"
        real.write_text("same", encoding="utf-8")
        link = self.folder / "link.txt"
        make_link(real, link)
        self.assertTrue(differs_from_disk(link, "same"))

    def test_a_folder_differs(self) -> None:
        self.assertTrue(differs_from_disk(self.folder, "x"))

    def test_text_that_cannot_be_encoded_differs(self) -> None:
        target = self.folder / "file.txt"
        write_whole(target, "x")
        self.assertTrue(differs_from_disk(target, "\ud800"))


class JsonObjectTest(TemporaryFolderTest):
    def write(self, text: str) -> Path:
        """Write the text to a data file of the folder and return its path."""
        path = self.folder / "data.json"
        path.write_text(text, encoding="utf-8")
        return path

    def test_an_object_is_read(self) -> None:
        self.assertEqual(read_json_object(self.write('{"a": [1]}')), {"a": [1]})

    def test_another_top_level_value_is_not_an_object(self) -> None:
        for text in ("[]", "3", '"text"', "null"):
            with self.subTest(text=text):
                with self.assertRaises(NotAnObjectError):
                    read_json_object(self.write(text))

    def test_broken_json_is_a_value_error_but_not_a_missing_object(self) -> None:
        with self.assertRaises(ValueError) as caught:
            read_json_object(self.write("{"))
        self.assertNotIsInstance(caught.exception, NotAnObjectError)

    def test_a_missing_file_is_an_os_error(self) -> None:
        with self.assertRaises(OSError):
            read_json_object(self.folder / "absent.json")

    def test_an_object_is_given_with_no_problem(self) -> None:
        self.assertEqual(read_json_object_or_problem(self.write('{"a": 1}')), ({"a": 1}, None))

    def test_a_list_is_a_problem_naming_the_file(self) -> None:
        data, problem = read_json_object_or_problem(self.write("[]"))
        self.assertIsNone(data)
        self.assertEqual(problem, "data.json does not hold an object")

    def test_text_that_is_not_json_is_a_problem(self) -> None:
        data, problem = read_json_object_or_problem(self.write("{"))
        self.assertIsNone(data)
        self.assertTrue(problem.startswith("cannot read data.json: "))

    def test_a_missing_file_is_a_problem(self) -> None:
        data, problem = read_json_object_or_problem(self.folder / "absent.json")
        self.assertIsNone(data)
        self.assertTrue(problem.startswith("cannot read absent.json: "))

    def test_a_rendered_object_reads_back_and_ends_in_a_newline(self) -> None:
        value = {"name": "caf\u00e9", "list": [1, 2], "nested": {"a": True}}
        text = render_json_object(value)
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(read_json_object(self.write(text)), value)

    def test_a_rendered_object_keeps_its_key_order_and_its_text_unescaped(self) -> None:
        text = render_json_object({"b": 1, "a": "caf\u00e9"})
        self.assertLess(text.index('"b"'), text.index('"a"'))
        self.assertIn("caf\u00e9", text)


class RemoveEmptyParentsTest(TemporaryFolderTest):
    def test_removes_empty_folders_up_to_but_not_the_root(self) -> None:
        deepest = self.folder / "a" / "b" / "c"
        deepest.mkdir(parents=True)
        remove_empty_parents(deepest, self.folder)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_stops_at_a_folder_that_holds_something(self) -> None:
        deepest = self.folder / "a" / "b" / "c"
        deepest.mkdir(parents=True)
        (self.folder / "a" / "keep.txt").write_text("x", encoding="utf-8")
        remove_empty_parents(deepest, self.folder)
        self.assertTrue((self.folder / "a").is_dir())
        self.assertFalse((self.folder / "a" / "b").exists())

    def test_does_nothing_for_a_start_outside_the_root(self) -> None:
        outside = self.folder / "outside"
        inside = self.folder / "root" / "x"
        outside.mkdir()
        inside.mkdir(parents=True)
        remove_empty_parents(outside, self.folder / "root")
        self.assertTrue(outside.is_dir())


class JsonObjectOfTest(unittest.TestCase):
    def test_a_text_that_holds_no_object_gives_an_empty_one(self) -> None:
        self.assertEqual(json_object_of('{"loaf": 2}'), {"loaf": 2})
        for text in ("", "not json", "[1]", '"text"', "null"):
            self.assertEqual(json_object_of(text), {}, text)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
