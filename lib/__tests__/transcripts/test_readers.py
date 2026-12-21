"""Tests of loading a transcript reader from the path of its Python file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from lib.transcripts.model import TokenWeights
from lib.transcripts.readers import READER_FUNCTIONS, READER_WEIGHTS, load_reader, token_weights

# CONSTANTS ---------------------------------------------------------------- #

# A reader with every function, and a data class that only loads when its module is listed while it runs.
COMPLETE_READER = (
    "from __future__ import annotations\n"
    "from dataclasses import dataclass\n"
    "from lib.transcripts.model import Thread\n"
    "@dataclass\n"
    "class Reading:\n"
    "    thread: Thread\n"
    + "".join(f"def {name}(*arguments):\n    return None\n" for name in READER_FUNCTIONS)
)

# CORE - READERS TESTS ---------------------------------------------------------------- #


class LoadReaderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)

    def write(self, name: str, text: str) -> Path:
        """Write a reader file into the test's folder."""
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_complete_reader_loads_once_per_file(self) -> None:
        path = self.write("complete.py", COMPLETE_READER)
        reader = load_reader(path)
        self.assertTrue(all(callable(getattr(reader, name)) for name in READER_FUNCTIONS))
        self.assertIs(load_reader(str(path)), reader)

    def test_two_files_are_two_readers(self) -> None:
        first = load_reader(self.write("first.py", COMPLETE_READER))
        second = load_reader(self.write("second.py", COMPLETE_READER))
        self.assertIsNot(first, second)

    def test_a_missing_file_raises_import_error(self) -> None:
        with self.assertRaises(ImportError):
            load_reader(self.folder / "missing.py")

    def test_a_reader_without_every_function_raises_import_error_naming_them(self) -> None:
        path = self.write("partial.py", f"def {READER_FUNCTIONS[0]}(path, cursor):\n    return None\n")
        with self.assertRaises(ImportError) as raised:
            load_reader(path)
        self.assertIn(READER_FUNCTIONS[-1], str(raised.exception))

    def test_a_reader_without_read_worker_meta_is_refused_naming_it(self) -> None:
        others = [name for name in READER_FUNCTIONS if name != "read_worker_meta"]
        path = self.write("no_meta.py", "".join(f"def {name}(*arguments):\n    return None\n" for name in others))
        with self.assertRaises(ImportError) as raised:
            load_reader(path)
        self.assertIn("read_worker_meta", str(raised.exception))

    def test_a_reader_that_fails_to_run_raises_its_error_and_can_load_once_fixed(self) -> None:
        path = self.write("broken.py", "raise RuntimeError('broken')\n")
        with self.assertRaises(RuntimeError):
            load_reader(path)
        path.write_text(COMPLETE_READER, encoding="utf-8")
        self.assertTrue(callable(load_reader(path).read_session))

    def test_a_reader_that_states_no_weights_gets_equal_weights(self) -> None:
        self.assertEqual(token_weights(load_reader(self.write("plain.py", COMPLETE_READER))), TokenWeights())

    def test_a_reader_gives_the_weights_it_states(self) -> None:
        text = COMPLETE_READER + f"from lib.transcripts.model import TokenWeights\n{READER_WEIGHTS} = TokenWeights(input=1, cache_write=2, cache_read=0, output=4)\n"
        self.assertEqual(token_weights(load_reader(self.write("weighted.py", text))), TokenWeights(input=1, cache_write=2, cache_read=0, output=4))

    def test_a_reader_whose_weights_are_not_valid_raises_import_error(self) -> None:
        stated = (
            "{'input': 1}",
            "TokenWeights(output=-1)",
            "TokenWeights(cache_read='0.1')",
            "TokenWeights(output=True)",
        )
        for index, weights in enumerate(stated):
            text = COMPLETE_READER + f"from lib.transcripts.model import TokenWeights\n{READER_WEIGHTS} = {weights}\n"
            with self.assertRaises(ImportError, msg=weights):
                load_reader(self.write(f"invalid{index}.py", text))


if __name__ == "__main__":
    unittest.main()
