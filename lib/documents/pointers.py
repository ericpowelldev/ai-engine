"""Pointers from a text to the documents beside it, rewritten to the paths of the documents' written copies."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import Mapping

# CONSTANTS ---------------------------------------------------------------- #

# A pointer to a document: its file's name in backticks, or the target of a link, an anchor of the link staying.
POINTER = re.compile(r"`(?P<code>[^`\n]+)`|\]\((?P<link>[^)\s#]+)(?P<anchor>#[^)\s]*)?\)")

# CORE - POINTERS ---------------------------------------------------------------- #


def rewrite_pointers(text: str, pointers: Mapping[str, str]) -> str:
    """Rewrite each pointer to a document that the pointers map by file name, in backticks or as a link target, to the document's path. A pointer to any other name stays."""

    def swap(match: "re.Match") -> str:
        """Give the path of the document that a matched pointer names, or the match itself when the document is unknown."""
        code = match.group("code")
        if code is not None:
            return f"`{pointers[code]}`" if code in pointers else match.group(0)
        link = match.group("link")
        if link in pointers:
            return f"]({pointers[link]}{match.group('anchor') or ''})"
        return match.group(0)

    return POINTER.sub(swap, text)
