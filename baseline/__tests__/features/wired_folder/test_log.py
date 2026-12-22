"""Tests of the wiring's log: its fingerprints and what it names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from baseline.file_names import WIRING_LOG_PATH
from baseline.features.wired_folder.log import WiringLog, fingerprint, log_text, read_log
from baseline.features.wired_folder.writer import Writer
from lib.files.files import write_whole

# CORE - LOG TESTS ---------------------------------------------------------------- #


class FingerprintTest(unittest.TestCase):
    def test_the_fingerprint_is_the_sha256_of_the_bytes(self) -> None:
        self.assertEqual(fingerprint(b"text"), hashlib.sha256(b"text").hexdigest())

    def test_a_file_added_with_a_fingerprint_keeps_it(self) -> None:
        log = WiringLog()
        log.add_file("a.md", "mod", "conn", "abc")
        self.assertEqual(log.files, [{"path": "a.md", "module": "mod", "connector": "conn", "sha256": "abc"}])

    def test_a_file_added_without_one_has_no_sha256_key(self) -> None:
        log = WiringLog()
        log.add_file("a.md", "mod", "conn")
        self.assertNotIn("sha256", log.files[0])

    def test_a_file_recorded_again_replaces_its_fingerprint(self) -> None:
        log = WiringLog()
        log.add_file("a.md", "mod", "conn", "old")
        log.add_file("a.md", "mod", "conn", "new")
        self.assertEqual([item["sha256"] for item in log.files], ["new"])


class WrittenLogTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.folder = Path(self._temporary.name)

    def wire(self, files: dict, module: str = "mod") -> Writer:
        """Write the files through a connector of the module and return the writer."""
        writer = Writer(self.folder)
        for path, content in files.items():
            writer.for_connector(module, "conn").write(path, content)
        writer.finish()
        return writer

    def test_the_log_holds_the_fingerprint_of_the_text_that_was_written(self) -> None:
        self.wire({"sub/one.md": "one\n"})
        entry = read_log(self.folder / WIRING_LOG_PATH).files[0]
        self.assertEqual(entry["sha256"], fingerprint((self.folder / "sub" / "one.md").read_bytes()))

    def test_a_changed_text_changes_the_fingerprint(self) -> None:
        self.wire({"one.md": "one\n"})
        before = read_log(self.folder / WIRING_LOG_PATH).files[0]["sha256"]
        self.wire({"one.md": "two\n"})
        self.assertNotEqual(read_log(self.folder / WIRING_LOG_PATH).files[0]["sha256"], before)

    def test_a_file_that_a_run_does_not_write_keeps_its_logged_fingerprint(self) -> None:
        first = self.wire({"one.md": "one\n", "two.md": "two\n"})
        kept = {item["path"]: item["sha256"] for item in first.log.files}
        second = Writer(self.folder)
        second.carry_forward("mod")
        second.finish()
        self.assertEqual({item["path"]: item["sha256"] for item in read_log(self.folder / WIRING_LOG_PATH).files}, kept)

    def test_a_value_kept_with_a_file_is_read_by_its_path_and_stays_when_a_run_does_not_write_the_file(self) -> None:
        writer = Writer(self.folder)
        writer.for_connector("mod", "conn").write("one.md", "one\n", value={"heat": [180]})
        writer.finish()
        second = Writer(self.folder)
        self.assertEqual(second.for_connector("mod", "conn").previous_log.value_of("one.md"), {"heat": [180]})
        second.carry_forward("mod")
        second.finish()
        log = read_log(self.folder / WIRING_LOG_PATH)
        self.assertEqual((log.value_of("one.md"), log.value_of("other.md")), ({"heat": [180]}, None))


class LogNamesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.path = Path(self._temporary.name) / WIRING_LOG_PATH

    def test_the_log_round_trips_the_brand_the_profile_and_the_project_profile(self) -> None:
        write_whole(self.path, log_text(WiringLog(brand="b", profile="p", project_profile="q")))
        log = read_log(self.path)
        self.assertEqual((log.brand, log.profile, log.project_profile), ("b", "p", "q"))

    def test_a_merge_keeps_the_names_of_the_run(self) -> None:
        merged = WiringLog(brand="b", profile="p", project_profile="q").merged_with(WiringLog(brand="x", profile="y"))
        self.assertEqual((merged.brand, merged.profile, merged.project_profile), ("b", "p", "q"))

    def test_a_project_profile_that_is_no_text_reads_as_none(self) -> None:
        write_whole(self.path, '{"project_profile": 3}')
        self.assertIsNone(read_log(self.path).project_profile)

    def test_a_missing_or_unusable_log_reads_as_none(self) -> None:
        self.assertIsNone(read_log(self.path))
        write_whole(self.path, "not json")
        self.assertIsNone(read_log(self.path))
        write_whole(self.path, "[]")
        self.assertIsNone(read_log(self.path))


if __name__ == "__main__":
    unittest.main()
