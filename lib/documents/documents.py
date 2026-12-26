"""Reading a markdown document from a file, and a JSON document from a file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional, Tuple

from lib.documents.frontmatter import split_document

# CORE - DOCUMENT READING ---------------------------------------------------------------- #


def read_document(path: Path) -> Tuple[Optional[dict], str, Optional[str]]:
    """Read one markdown document, giving its frontmatter group (None when it has none), its body, and a problem."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, ValueError) as error:
        return None, "", f"cannot read: {error}"
    return split_document(text)


def read_json_document(path: Path) -> Tuple[Any, Optional[str]]:
    """Read a JSON document, giving its value or a problem."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig")), None
    except (OSError, ValueError) as error:
        return None, f"cannot read: {error}"
