"""A fixture check: it removes the spaces around a written label."""

# IMPORTS ---------------------------------------------------------------- #

import os
import sys
from pathlib import Path

label = Path(os.environ["ENGINE_CHECK_FILE"])
text = label.read_text(encoding="utf-8")
if text == text.strip():
    raise SystemExit(0)
label.write_text(text.strip(), encoding="utf-8")
print("Removed the spaces around the label.", file=sys.stderr)
raise SystemExit(2)
