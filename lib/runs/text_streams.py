"""The one form of the text that the engine's processes pass to each other and to an agent, whatever the system's own: its encoding, for the streams of this process and for a Python that it starts, and its line ends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import sys
from typing import Dict, Mapping

# CONSTANTS ---------------------------------------------------------------- #

STREAM_ENCODING = "utf-8"

# The variable from which a Python takes the encoding of its standard streams when it starts.
PYTHON_ENCODING_VARIABLE = "PYTHONIOENCODING"

# CORE - STREAMS ---------------------------------------------------------------- #


def use_stream_encoding() -> None:
    """Make the standard streams of this process use the encoding, where Python on Windows would use the system's code page. How a stream treats a character it cannot read or write stays, and a stream that is missing or replaced is left alone."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding=STREAM_ENCODING, errors=stream.errors)


def use_unix_line_ends() -> None:
    """Make the standard output of this process end each line with a line feed alone, where Python on Windows would add a carriage return. A stream that is missing or replaced is left alone."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(newline="\n")


def with_stream_encoding(environment: Mapping[str, str]) -> Dict[str, str]:
    """Give a copy of an environment that makes a Python started with it use the encoding for its standard streams."""
    return {**environment, PYTHON_ENCODING_VARIABLE: STREAM_ENCODING}
