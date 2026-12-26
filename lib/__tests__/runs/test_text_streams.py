"""Tests of the encoding of the standard streams, of this process and of a Python that it starts, and of their line ends."""

# IMPORTS ---------------------------------------------------------------- #

import io
import subprocess
import sys
import unittest
from unittest import mock

from lib.__tests__.environments import system_variables
from lib.runs.text_streams import STREAM_ENCODING, use_stream_encoding, use_unix_line_ends, with_stream_encoding

# CONSTANTS ---------------------------------------------------------------- #

TEXT = "caf\u00e9 \u2192 \u4e2d"

# CORE - TESTS ---------------------------------------------------------------- #


class TextStreamsTest(unittest.TestCase):
    def test_streams_of_another_encoding_read_and_write_the_text(self) -> None:
        given = io.TextIOWrapper(io.BytesIO(TEXT.encode(STREAM_ENCODING)), encoding="cp1252")
        written = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="replace")
        with mock.patch.multiple(sys, stdin=given, stdout=written, stderr=None):
            use_stream_encoding()
            print(sys.stdin.read(), end="", flush=True)
        self.assertEqual(written.buffer.getvalue().decode(STREAM_ENCODING), TEXT)
        self.assertEqual(written.errors, "replace")

    def test_a_replaced_stream_is_left_alone(self) -> None:
        with mock.patch.multiple(sys, stdin=None, stdout=io.StringIO(), stderr=io.StringIO()):
            use_stream_encoding()
            print(TEXT, end="")
            self.assertEqual((sys.stdin, sys.stdout.getvalue()), (None, TEXT))

    def test_a_line_ends_with_a_line_feed_alone(self) -> None:
        written = io.TextIOWrapper(io.BytesIO(), encoding=STREAM_ENCODING, newline="\r\n")
        with mock.patch.object(sys, "stdout", written):
            use_unix_line_ends()
            print("rye", flush=True)
        self.assertEqual(written.buffer.getvalue(), b"rye\n")
        with mock.patch.object(sys, "stdout", None):
            use_unix_line_ends()

    def test_a_started_python_uses_the_encoding(self) -> None:
        environment = with_stream_encoding({**system_variables(), "PYTHONUTF8": "0"})
        done = subprocess.run([sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read())"], input=TEXT, capture_output=True, encoding=STREAM_ENCODING, env=environment)
        self.assertEqual((done.returncode, done.stdout), (0, TEXT))


if __name__ == "__main__":
    unittest.main()
