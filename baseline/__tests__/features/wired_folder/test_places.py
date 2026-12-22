"""Tests of the places file: writing it through the writer and reading it from the wired folder alone."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.file_names import LOCAL_FOLDER_NAME, MODULE_DATA_FOLDER_NAME, PLACES_PATH, STATE_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.wired_folder.places import Places, PlacesError, places_of, read_places, write_places
from baseline.features.wired_folder.writer import Writer

# CORE - PLACES TESTS ---------------------------------------------------------------- #


class PlacesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.folder = self.root / "wired"
        self.profile = self.root / "bakery"
        self.engine = self.root / "engine"

    def wire(self, places: Places) -> Writer:
        """Write the places file through a writer of the wired folder and finish the run."""
        writer = Writer(self.folder)
        write_places(writer.for_connector("baseline", "places"), places)
        writer.finish()
        return writer

    def test_the_places_come_from_the_profile_folder_and_the_entries_names(self) -> None:
        places = places_of(self.profile, self.engine, {"recipes": self.root / "mods" / "recipes"}, self.root / "cakes" / ".profile")
        self.assertEqual(places.profile_folder, str(self.profile))
        self.assertEqual(places.state_folder, str(self.profile / LOCAL_FOLDER_NAME / STATE_FOLDER_NAME))
        self.assertEqual(places.module_data_folder, str(self.profile / LOCAL_FOLDER_NAME / MODULE_DATA_FOLDER_NAME))
        self.assertEqual(places.project_profile_folder, str(self.root / "cakes" / ".profile"))
        self.assertEqual(places.engine_root, str(self.engine))
        self.assertEqual(places.module_folders, {"recipes": str(self.root / "mods" / "recipes")})

    def test_what_is_written_is_what_is_read(self) -> None:
        places = places_of(self.profile, self.engine, {"a": self.root / "a", "b": self.root / "b"}, self.root / "cakes")
        self.wire(places)
        self.assertEqual(read_places(self.folder), places)

    def test_no_project_profile_is_none_and_stays_none(self) -> None:
        places = places_of(self.profile, self.engine, {})
        self.assertIsNone(places.project_profile_folder)
        self.wire(places)
        self.assertIsNone(read_places(self.folder).project_profile_folder)

    def test_the_file_is_a_logged_file_written_through_the_writer(self) -> None:
        writer = self.wire(places_of(self.profile, self.engine, {}))
        self.assertEqual([item["path"] for item in json.loads((self.folder / WIRING_LOG_PATH).read_text())["files"]], [PLACES_PATH])
        self.assertEqual(list(writer.kept_texts()), [PLACES_PATH])

    def test_writing_it_again_unchanged_writes_nothing_and_changed_updates_it(self) -> None:
        places = places_of(self.profile, self.engine, {"a": self.root / "a"})
        self.wire(places)
        self.assertEqual(self.wire(places).changes, [])
        changed = places_of(self.profile, self.engine, {"a": self.root / "elsewhere"})
        self.assertEqual([(c.action, c.path) for c in self.wire(changed).changes], [("update", PLACES_PATH)])
        self.assertEqual(read_places(self.folder), changed)

    def test_a_file_of_the_user_at_the_places_name_is_left_alone(self) -> None:
        (self.folder / PLACES_PATH).parent.mkdir(parents=True)
        (self.folder / PLACES_PATH).write_text("mine")
        self.assertFalse(write_places(Writer(self.folder).for_connector("baseline", "places"), places_of(self.profile, self.engine, {})))
        self.assertEqual((self.folder / PLACES_PATH).read_text(), "mine")

    def test_a_missing_or_unusable_file_raises_a_places_error(self) -> None:
        with self.assertRaises(PlacesError):
            read_places(self.folder)
        (self.folder / PLACES_PATH).parent.mkdir(parents=True)
        target = self.folder / PLACES_PATH
        for text in ("not json", "[]", "{}", json.dumps({**places_of(self.profile, self.engine, {}).to_dict(), "module_folders": {"a": 1}}), json.dumps({**places_of(self.profile, self.engine, {}).to_dict(), "engine_root": 3}), json.dumps({**places_of(self.profile, self.engine, {"a": self.root / "a"}).to_dict(), "module_names": {"a": "../out"}})):
            target.write_text(text)
            with self.assertRaises(PlacesError, msg=text):
                read_places(self.folder)


if __name__ == "__main__":
    unittest.main()
